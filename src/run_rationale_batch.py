"""Submit and collect the frozen-train rationale job through OpenAI Batch API.

The batch request contains only privacy-reviewed train text and its frozen gold
labels. It never reads dev/test and never changes ``data/final/v1``.

Commands:
    python src/run_rationale_batch.py submit
    python src/run_rationale_batch.py status
    python src/run_rationale_batch.py collect
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import urllib.error
import urllib.request
import uuid

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
sys.path.insert(0, str(SRC))
from generate_rationales import (  # noqa: E402
    DEFAULT_DATA_ROOT,
    DEFAULT_ENV_FILE,
    DEFAULT_INPUT,
    DEFAULT_OUTPUT,
    DEFAULT_LOG,
    DEFAULT_MANIFEST,
    GENERATOR_VERSION,
    PROMPT_HASH,
    PROMPT_VERSION,
    TEMPERATURE,
    TOP_P,
    MAX_OUTPUT_TOKENS,
    TEACHER_MODEL_FALLBACK,
    extract_text,
    file_sha256,
    load_dotenv,
    prompt_for,
    read_jsonl,
    validate_input,
    write_json,
)

DEFAULT_BATCH_INPUT = DEFAULT_DATA_ROOT / "runs" / "teacher" / "batch_input.jsonl"
DEFAULT_BATCH_MANIFEST = DEFAULT_DATA_ROOT / "runs" / "teacher" / "batch_manifest.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def api_json(base_url: str, key: str, method: str, path: str, body: dict | None = None) -> dict:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Do not print the raw response: it can contain request details.
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw).get("error", {})
            kind = parsed.get("type", "http_error")
            code = parsed.get("code", exc.code)
        except Exception:
            kind, code = "http_error", exc.code
        raise RuntimeError(f"OpenAI API {exc.code}: {kind}/{code}") from exc


def upload_batch_file(base_url: str, key: str, path: Path) -> dict:
    boundary = "----CodexBatch" + uuid.uuid4().hex
    payload = path.read_bytes()
    parts = [
        f"--{boundary}\r\n".encode(),
        b'Content-Disposition: form-data; name="purpose"\r\n\r\n',
        b"batch\r\n",
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'.encode(),
        b"Content-Type: application/jsonl\r\n\r\n",
        payload,
        b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    request = urllib.request.Request(
        base_url.rstrip("/") + "/files",
        data=b"".join(parts),
        method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw).get("error", {})
            kind = parsed.get("type", "http_error")
            code = parsed.get("code", exc.code)
        except Exception:
            kind, code = "http_error", exc.code
        raise RuntimeError(f"OpenAI file upload {exc.code}: {kind}/{code}") from exc


def config(env_file: Path) -> tuple[str, str, str]:
    values = load_dotenv(env_file)
    key = values.get("OPENAI_API_KEY") or values.get("OPENAI_KEY")
    base = values.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = values.get("OPENAI_MODEL") or TEACHER_MODEL_FALLBACK
    if not key:
        raise ValueError("Missing OPENAI_API_KEY or OPENAI_KEY")
    return key, base, model


def existing_ok_ids(output: Path) -> set[str]:
    if not output.exists():
        return set()
    rows = read_jsonl(output)
    ids: set[str] = set()
    for row in rows:
        if row.get("status") != "ok" or not row.get("rationale"):
            continue
        if row.get("prompt_hash") != PROMPT_HASH or row.get("generator_version") != GENERATOR_VERSION:
            raise ValueError("Existing rationale output uses a different generator/prompt version")
        if row["example_id"] in ids:
            raise ValueError("Duplicate existing rationale ID")
        ids.add(row["example_id"])
    return ids


def submit(args: argparse.Namespace) -> int:
    key, base, model = config(args.env_file)
    rows = read_jsonl(args.input)
    validate_input(rows)
    completed = existing_ok_ids(args.output)
    pending = [row for row in rows if row["example_id"] not in completed]
    if not pending:
        print("NO_PENDING_RATIONALES")
        return 0
    if args.batch_manifest.exists():
        old = json.loads(args.batch_manifest.read_text(encoding="utf-8"))
        if old.get("status") not in {"completed", "failed", "expired", "cancelled"}:
            raise RuntimeError(f"An active batch already exists: {old.get('batch_id')} ({old.get('status')})")

    args.batch_input.parent.mkdir(parents=True, exist_ok=True)
    with args.batch_input.open("w", encoding="utf-8", newline="\n") as handle:
        for row in pending:
            body = {
                "model": model,
                "instructions": __import__("generate_rationales").SYSTEM_INSTRUCTIONS,
                "input": prompt_for(row),
                "temperature": TEMPERATURE,
                "top_p": TOP_P,
                "max_output_tokens": MAX_OUTPUT_TOKENS,
                "store": False,
            }
            request = {
                "custom_id": f"rationale-{row['example_id']}",
                "method": "POST",
                "url": "/v1/responses",
                "body": body,
            }
            handle.write(json.dumps(request, ensure_ascii=False, separators=(",", ":")) + "\n")
    uploaded = upload_batch_file(base, key, args.batch_input)
    batch = api_json(
        base,
        key,
        "POST",
        "/batches",
        {
            "input_file_id": uploaded["id"],
            "endpoint": "/v1/responses",
            "completion_window": "24h",
            "metadata": {
                "purpose": "vipragsent_train_rationales",
                "generator_version": GENERATOR_VERSION,
                "prompt_hash": PROMPT_HASH,
            },
            "output_expires_after": {"anchor": "created_at", "seconds": 2592000},
        },
    )
    manifest = {
        "generator_version": GENERATOR_VERSION,
        "prompt_version": PROMPT_VERSION,
        "prompt_hash": PROMPT_HASH,
        "input": str(args.input.resolve()),
        "input_sha256": file_sha256(args.input),
        "batch_input": str(args.batch_input.resolve()),
        "batch_input_sha256": file_sha256(args.batch_input),
        "output": str(args.output.resolve()),
        "log": str(args.log.resolve()),
        "requested_model": model,
        "base_url": base.rstrip("/"),
        "temperature": TEMPERATURE,
        "top_p": TOP_P,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "train_rows_total": len(rows),
        "rows_already_completed": len(completed),
        "rows_submitted": len(pending),
        "input_file_id": uploaded["id"],
        "batch_id": batch["id"],
        "status": batch.get("status", "validating"),
        "submitted_at": utc_now(),
    }
    write_json(args.batch_manifest, manifest)
    print(f"BATCH_SUBMITTED id={batch['id']} requests={len(pending)} status={batch.get('status')}")
    return 0


def status(args: argparse.Namespace) -> int:
    key, base, _ = config(args.env_file)
    manifest = json.loads(args.batch_manifest.read_text(encoding="utf-8"))
    batch = api_json(base, key, "GET", f"/batches/{manifest['batch_id']}")
    manifest.update(
        {
            "status": batch.get("status"),
            "request_counts": batch.get("request_counts"),
            "output_file_id": batch.get("output_file_id"),
            "error_file_id": batch.get("error_file_id"),
            "last_checked_at": utc_now(),
        }
    )
    write_json(args.batch_manifest, manifest)
    counts = batch.get("request_counts") or {}
    print(f"BATCH_STATUS id={batch.get('id')} status={batch.get('status')} counts={counts}")
    return 0


def extract_batch_results(content: bytes) -> list[dict]:
    results = []
    for line in content.decode("utf-8").splitlines():
        if line.strip():
            results.append(json.loads(line))
    return results


def collect(args: argparse.Namespace) -> int:
    key, base, model = config(args.env_file)
    manifest = json.loads(args.batch_manifest.read_text(encoding="utf-8"))
    batch = api_json(base, key, "GET", f"/batches/{manifest['batch_id']}")
    status_value = batch.get("status")
    manifest.update({"status": status_value, "last_checked_at": utc_now()})
    if status_value != "completed":
        write_json(args.batch_manifest, manifest)
        print(f"BATCH_NOT_READY status={status_value}")
        return 3
    output_file_id = batch.get("output_file_id")
    if not output_file_id:
        raise RuntimeError("Completed batch has no output_file_id")
    request = urllib.request.Request(
        base.rstrip("/") + f"/files/{output_file_id}/content",
        method="GET",
        headers={"Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        results = extract_batch_results(response.read())
    source_rows = {row["example_id"]: row for row in read_jsonl(args.input)}
    output_ids = existing_ok_ids(args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.log.parent.mkdir(parents=True, exist_ok=True)
    successes = 0
    failures = 0
    with args.output.open("a", encoding="utf-8", newline="\n") as out, args.log.open(
        "a", encoding="utf-8", newline="\n"
    ) as log:
        for line in results:
            custom_id = line.get("custom_id", "")
            example_id = custom_id.removeprefix("rationale-")
            if example_id in output_ids or example_id not in source_rows:
                continue
            response = line.get("response") or {}
            body = response.get("body") or {}
            rationale = extract_text(body)
            common = {
                "example_id": example_id,
                "gold_labels_json": json.dumps(source_rows[example_id]["labels"], ensure_ascii=False, sort_keys=True),
                "prompt_hash": PROMPT_HASH,
                "generator_version": GENERATOR_VERSION,
                "generated_at": utc_now(),
                "requested_model": model,
            }
            if response.get("status_code") == 200 and rationale:
                usage = body.get("usage", {}) or {}
                row = {
                    **common,
                    "status": "ok",
                    "rationale": " ".join(rationale.split()),
                    "teacher_model": body.get("model") or model,
                    "response_id": body.get("id", ""),
                    "response_status": body.get("status", ""),
                    "input_tokens": usage.get("input_tokens"),
                    "output_tokens": usage.get("output_tokens"),
                    "total_tokens": usage.get("total_tokens"),
                    "attempts": 1,
                }
                out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
                log.write(json.dumps({k: v for k, v in row.items() if k != "rationale"}, ensure_ascii=False) + "\n")
                output_ids.add(example_id)
                successes += 1
            else:
                error = line.get("error") or {}
                log.write(
                    json.dumps(
                        {
                            **common,
                            "status": "failed",
                            "error_type": error.get("type", "batch_request_failed"),
                            "error_code": error.get("code", response.get("status_code", "unknown")),
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                failures += 1
    total_expected = int(manifest.get("rows_already_completed", 0)) + int(manifest.get("rows_submitted", 0))
    manifest.update(
        {
            "output_file_id": output_file_id,
            "collected_at": utc_now(),
            "batch_output_lines": len(results),
            "collected_successes": successes,
            "collected_failures": failures,
            "rows_completed_total": len(output_ids),
            "status": "complete" if failures == 0 and len(output_ids) == total_expected else "partial",
        }
    )
    write_json(args.batch_manifest, manifest)
    print(
        f"BATCH_COLLECTED status={manifest['status']} output_lines={len(results)} "
        f"success={successes} failed={failures} total_completed={len(output_ids)}/{total_expected}"
    )
    return 0 if manifest["status"] == "complete" else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["submit", "status", "collect"])
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--batch-input", type=Path, default=DEFAULT_BATCH_INPUT)
    parser.add_argument("--batch-manifest", type=Path, default=DEFAULT_BATCH_MANIFEST)
    args = parser.parse_args()
    if args.command == "submit":
        return submit(args)
    if args.command == "status":
        return status(args)
    return collect(args)


if __name__ == "__main__":
    raise SystemExit(main())
