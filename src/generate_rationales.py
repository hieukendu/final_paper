"""Generate teacher rationales for the frozen ViPragSent train gold only.

This is a resumable sidecar generator. It never edits the frozen gold JSONL,
never reads dev/test, and never sends source IDs or annotator metadata to the
teacher API. The generated sidecar is suitable for the later human rationale
audit described in ``huh/annonator/03_rationale_audit/README.md``.

Example:
    python src/generate_rationales.py --limit 2 --workers 1
    python src/generate_rationales.py --workers 4
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_ROOT = ROOT / "huh"
DEFAULT_ENV_FILE = ROOT / ".env"
DEFAULT_INPUT = DEFAULT_DATA_ROOT / "data" / "final" / "v1" / "train.jsonl"
DEFAULT_OUTPUT = DEFAULT_DATA_ROOT / "runs" / "teacher" / "train_rationales.jsonl"
DEFAULT_LOG = DEFAULT_DATA_ROOT / "runs" / "teacher" / "generation_log.jsonl"
DEFAULT_MANIFEST = DEFAULT_DATA_ROOT / "runs" / "teacher" / "generation_manifest.json"

GENERATOR_VERSION = "vipragsent-rationale-generator-v1.0"
PROMPT_VERSION = "vipragsent-rationale-prompt-v1.0"
TEACHER_MODEL_FALLBACK = "gpt-4o-mini-2024-07-18"
TEMPERATURE = 0
TOP_P = 1
MAX_OUTPUT_TOKENS = 160
REQUEST_TIMEOUT_SECONDS = 120
RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504}

SYSTEM_INSTRUCTIONS = """Bạn là teacher tạo rationale huấn luyện cho bộ dữ liệu ViPragSent.
Hãy viết một rationale ngắn bằng tiếng Việt cho câu đầu vào dựa trên các gold labels
nội bộ được cung cấp. Gold labels chỉ dùng để định hướng giải thích, tuyệt đối không
được xuất ra trong câu trả lời.

Quy tắc bắt buộc:
1. Chỉ xuất 1 hoặc 2 câu văn tiếng Việt, không tiêu đề, không bullet, không JSON.
2. Chỉ nêu tín hiệu quan sát được trong chính câu; không bịa người nói, hoàn cảnh,
   lịch sử hội thoại, ý định ngoài câu, hay kiến thức bên ngoài.
3. Không lặp nguyên văn toàn bộ câu và không chép một đoạn dài của câu.
4. Không xuất tên trường nhãn, số 0/1, tên lớp emotion/polarity, hay câu kiểu
   'nhãn là ...'. Hãy mô tả bằng chứng ngôn ngữ một cách tự nhiên.
5. Nếu câu không có tín hiệu rõ cho một hiện tượng, chỉ nói điều đó khi có căn cứ
   từ câu; không suy đoán để làm rationale nghe hợp lý.
6. Không dùng human rationale hoặc metadata nguồn; chúng không được cung cấp.
"""

PROMPT_HASH = hashlib.sha256(
    (PROMPT_VERSION + "\n" + SYSTEM_INSTRUCTIONS).encode("utf-8")
).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_dotenv(path: Path) -> dict[str, str]:
    """Read simple KEY=value dotenv entries without printing secret values."""
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[name] = value
    return values


def read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_number}: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"Expected object at {path}:{line_number}")
            rows.append(row)
    return rows


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def append_jsonl(path: Path, row: dict, lock: threading.Lock) -> None:
    encoded = json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
    with lock:
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(encoded)
            handle.flush()


def prompt_for(row: dict) -> str:
    labels = json.dumps(row["labels"], ensure_ascii=False, sort_keys=True)
    return (
        "CÂU CẦN GIẢI THÍCH:\n"
        f"{row['text']}\n\n"
        "GOLD LABELS NỘI BỘ (không được nhắc lại trong output):\n"
        f"{labels}\n\n"
        "Viết rationale theo đúng các quy tắc ở system instruction."
    )


def extract_text(response: dict) -> str:
    direct = response.get("output_text")
    if isinstance(direct, str) and direct.strip():
        return direct.strip()
    pieces: list[str] = []
    for item in response.get("output", []) or []:
        for content in item.get("content", []) or []:
            if content.get("type") == "output_text" and isinstance(content.get("text"), str):
                pieces.append(content["text"])
    return "\n".join(pieces).strip()


def error_summary(status: int | None, body: bytes) -> tuple[str, str]:
    """Return safe error fields; never return the raw response body."""
    try:
        parsed = json.loads(body.decode("utf-8", errors="replace"))
        error = parsed.get("error", {}) if isinstance(parsed, dict) else {}
        return str(error.get("type", "http_error")), str(error.get("code", status or "unknown"))
    except Exception:
        return "http_error", str(status or "unknown")


def request_one(row: dict, api_key: str, base_url: str, model: str, max_attempts: int) -> dict:
    payload = {
        "model": model,
        "instructions": SYSTEM_INSTRUCTIONS,
        "input": prompt_for(row),
        "temperature": TEMPERATURE,
        "top_p": TOP_P,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "store": False,
    }
    request_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        base_url.rstrip("/") + "/responses",
        data=request_body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    last_type = ""
    last_code = ""
    for attempt in range(1, max_attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                parsed = json.loads(response.read().decode("utf-8"))
                rationale = extract_text(parsed)
                if not rationale:
                    return {
                        "status": "failed",
                        "error_type": "empty_output",
                        "error_code": "empty_output",
                        "attempts": attempt,
                    }
                usage = parsed.get("usage", {}) or {}
                return {
                    "status": "ok",
                    "rationale": " ".join(rationale.split()),
                    "teacher_model": parsed.get("model") or model,
                    "requested_model": model,
                    "response_id": parsed.get("id", ""),
                    "response_status": parsed.get("status", ""),
                    "input_tokens": usage.get("input_tokens"),
                    "output_tokens": usage.get("output_tokens"),
                    "total_tokens": usage.get("total_tokens"),
                    "attempts": attempt,
                }
        except urllib.error.HTTPError as exc:
            body = exc.read()
            last_type, last_code = error_summary(exc.code, body)
            if exc.code not in RETRYABLE_STATUS or attempt == max_attempts:
                return {
                    "status": "failed",
                    "error_type": last_type,
                    "error_code": last_code,
                    "http_status": exc.code,
                    "attempts": attempt,
                }
            retry_after = exc.headers.get("Retry-After")
            try:
                delay = min(60.0, max(1.0, float(retry_after))) if retry_after else min(60.0, 2.0 ** (attempt - 1))
            except ValueError:
                delay = min(60.0, 2.0 ** (attempt - 1))
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_type, last_code = type(exc).__name__, "transport_or_json"
            if attempt == max_attempts:
                return {
                    "status": "failed",
                    "error_type": last_type,
                    "error_code": last_code,
                    "attempts": attempt,
                }
            time.sleep(min(60.0, 2.0 ** (attempt - 1)))
    return {"status": "failed", "error_type": last_type, "error_code": last_code, "attempts": max_attempts}


def validate_input(rows: list[dict]) -> None:
    if not rows:
        raise ValueError("Training input is empty")
    ids = [row.get("example_id") for row in rows]
    if any(not value for value in ids) or len(ids) != len(set(ids)):
        raise ValueError("Train input must have unique non-empty example_id values")
    invalid = []
    for row in rows:
        if row.get("split") != "train":
            invalid.append((row.get("example_id"), "split"))
        if row.get("privacy_review") != "human_kept":
            invalid.append((row.get("example_id"), "privacy_review"))
        if not isinstance(row.get("text"), str) or not row["text"].strip():
            invalid.append((row.get("example_id"), "text"))
        if not isinstance(row.get("labels"), dict) or not row["labels"]:
            invalid.append((row.get("example_id"), "labels"))
    if invalid:
        raise ValueError(f"Input validation failed: {invalid[:5]}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--model", default=None)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--max-attempts", type=int, default=6)
    parser.add_argument("--limit", type=int, default=None, help="Smoke/resume limit; omit for all train rows")
    args = parser.parse_args()

    if args.workers < 1 or args.max_attempts < 1:
        raise ValueError("workers and max-attempts must be positive")
    if not args.env_file.exists():
        raise FileNotFoundError(args.env_file)
    if not args.input.exists():
        raise FileNotFoundError(args.input)

    env = load_dotenv(args.env_file)
    api_key = env.get("OPENAI_API_KEY") or env.get("OPENAI_KEY")
    base_url = env.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = args.model or env.get("OPENAI_MODEL") or TEACHER_MODEL_FALLBACK
    if not api_key:
        raise ValueError("Missing OPENAI_API_KEY or OPENAI_KEY in dotenv file")
    if not base_url.startswith("http"):
        raise ValueError("OPENAI_BASE_URL must be an http(s) URL")

    all_rows = read_jsonl(args.input)
    validate_input(all_rows)
    selected_rows = all_rows[: args.limit] if args.limit is not None else all_rows
    selected_ids = {row["example_id"] for row in selected_rows}

    existing: dict[str, dict] = {}
    if args.output.exists():
        for row in read_jsonl(args.output):
            example_id = row.get("example_id")
            if not example_id or example_id in existing:
                raise ValueError(f"Duplicate/empty existing rationale ID in {args.output}")
            if row.get("prompt_hash") != PROMPT_HASH or row.get("generator_version") != GENERATOR_VERSION:
                raise ValueError("Existing rationale file uses a different generator/prompt version")
            existing[example_id] = row
    extra_ids = set(existing) - {row["example_id"] for row in all_rows}
    if extra_ids:
        raise ValueError(f"Existing output contains IDs outside train: {sorted(extra_ids)[:3]}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.log.parent.mkdir(parents=True, exist_ok=True)
    completed = {example_id for example_id, row in existing.items() if row.get("status") == "ok" and row.get("rationale")}
    pending = [row for row in selected_rows if row["example_id"] not in completed]
    run_id = uuid.uuid4().hex
    manifest = {
        "generator_version": GENERATOR_VERSION,
        "prompt_version": PROMPT_VERSION,
        "prompt_hash": PROMPT_HASH,
        "input": str(args.input.resolve()),
        "input_sha256": file_sha256(args.input),
        "output": str(args.output.resolve()),
        "requested_model": model,
        "base_url": base_url.rstrip("/"),
        "temperature": TEMPERATURE,
        "top_p": TOP_P,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "train_rows_total": len(all_rows),
        "rows_selected_this_invocation": len(selected_rows),
        "rows_already_completed": len(completed),
        "rows_pending_at_start": len(pending),
        "run_id": run_id,
        "started_at": utc_now(),
        "status": "running",
    }
    write_json(args.manifest, manifest)

    lock = threading.Lock()
    successes = 0
    failures = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        future_map = {
            pool.submit(request_one, row, api_key, base_url, model, args.max_attempts): row
            for row in pending
        }
        for index, future in enumerate(as_completed(future_map), start=1):
            source = future_map[future]
            result = future.result()
            common = {
                "example_id": source["example_id"],
                "gold_labels_json": json.dumps(source["labels"], ensure_ascii=False, sort_keys=True),
                "prompt_hash": PROMPT_HASH,
                "generator_version": GENERATOR_VERSION,
                "generated_at": utc_now(),
            }
            output_row = {**common, **result}
            append_jsonl(args.log, {k: v for k, v in output_row.items() if k != "rationale"}, lock)
            if result.get("status") == "ok":
                append_jsonl(args.output, output_row, lock)
                successes += 1
            else:
                failures += 1
                append_jsonl(args.log, {**common, "event": "generation_failed", **result}, lock)
            if index == 1 or index % 25 == 0 or index == len(pending):
                print(
                    f"PROGRESS completed_new={index}/{len(pending)} "
                    f"success={successes} failed={failures} total_existing={len(completed)+successes}",
                    flush=True,
                )

    final_completed = len(completed) + successes
    manifest.update(
        {
            "finished_at": utc_now(),
            "rows_succeeded_this_invocation": successes,
            "rows_failed_this_invocation": failures,
            "rows_completed_total_estimate": final_completed,
            "status": "complete" if failures == 0 and final_completed == len(selected_rows) else "partial",
        }
    )
    write_json(args.manifest, manifest)
    print(
        f"DONE status={manifest['status']} selected={len(selected_rows)} "
        f"completed={final_completed} failed={failures} output={args.output}",
        flush=True,
    )
    return 0 if failures == 0 and final_completed == len(selected_rows) else 2


if __name__ == "__main__":
    raise SystemExit(main())
