"""Cancel the oversized rationale batch, submit disjoint smaller batches, and collect them.

The current single-batch manifest is kept as an audit trail. This script never
submits the same example_id to two replacement batches and merges results only
after every replacement batch is complete.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
sys.path.insert(0, str(SRC))
from generate_rationales import (  # noqa: E402
    DEFAULT_DATA_ROOT,
    DEFAULT_ENV_FILE,
    DEFAULT_INPUT,
    DEFAULT_OUTPUT,
    DEFAULT_LOG,
    GENERATOR_VERSION,
    PROMPT_HASH,
    PROMPT_VERSION,
    TEMPERATURE,
    TOP_P,
    MAX_OUTPUT_TOKENS,
    extract_text,
    file_sha256,
    load_dotenv,
    prompt_for,
    read_jsonl,
    validate_input,
    write_json,
)
from run_rationale_batch import api_json, config, upload_batch_file  # noqa: E402

DEFAULT_CURRENT_MANIFEST = DEFAULT_DATA_ROOT / "runs" / "teacher" / "batch_manifest.json"
DEFAULT_GROUP_MANIFEST = DEFAULT_DATA_ROOT / "runs" / "teacher" / "parallel_manifest.json"
DEFAULT_INPUT_DIR = DEFAULT_DATA_ROOT / "runs" / "teacher" / "parallel_inputs"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def existing_ok_ids(output: Path) -> set[str]:
    if not output.exists():
        return set()
    ids: set[str] = set()
    for row in read_jsonl(output):
        if row.get("status") == "ok" and row.get("rationale"):
            if row.get("prompt_hash") != PROMPT_HASH or row.get("generator_version") != GENERATOR_VERSION:
                raise ValueError("Existing output uses a different generator/prompt version")
            if row["example_id"] in ids:
                raise ValueError("Duplicate existing rationale ID")
            ids.add(row["example_id"])
    return ids


def cancel_current(args: argparse.Namespace) -> int:
    key, base, _ = config(args.env_file)
    manifest = json.loads(args.current_manifest.read_text(encoding="utf-8"))
    batch_id = manifest["batch_id"]
    current = api_json(base, key, "GET", f"/batches/{batch_id}")
    status = current.get("status")
    if status in {"completed", "failed", "expired", "cancelled"}:
        print(f"CURRENT_BATCH_ALREADY_TERMINAL id={batch_id} status={status}")
        return 0
    cancelled = api_json(base, key, "POST", f"/batches/{batch_id}/cancel")
    manifest.update({"status": cancelled.get("status", "cancelling"), "cancel_requested_at": now()})
    write_json(args.current_manifest, manifest)
    print(f"CURRENT_BATCH_CANCEL_REQUESTED id={batch_id} status={cancelled.get('status')}")
    return 0


def build_part(path: Path, rows: list[dict], model: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    from generate_rationales import SYSTEM_INSTRUCTIONS

    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            body = {
                "model": model,
                "instructions": SYSTEM_INSTRUCTIONS,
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


def submit_part(base: str, key: str, model: str, part_index: int, path: Path) -> dict:
    uploaded = upload_batch_file(base, key, path)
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
                "purpose": "vipragsent_train_rationales_parallel",
                "part": str(part_index),
                "generator_version": GENERATOR_VERSION,
                "prompt_hash": PROMPT_HASH,
            },
            "output_expires_after": {"anchor": "created_at", "seconds": 2592000},
        },
    )
    return {
        "part": part_index,
        "input_path": str(path.resolve()),
        "input_sha256": file_sha256(path),
        "requests": sum(1 for _ in path.open(encoding="utf-8")),
        "input_file_id": uploaded["id"],
        "batch_id": batch["id"],
        "status": batch.get("status", "validating"),
    }


def submit_parallel(args: argparse.Namespace) -> int:
    key, base, model = config(args.env_file)
    rows = read_jsonl(args.input)
    validate_input(rows)
    completed = existing_ok_ids(args.output)
    pending = [row for row in rows if row["example_id"] not in completed]
    if not pending:
        print("NO_PENDING_RATIONALES")
        return 0
    if args.parts < 2:
        raise ValueError("Use at least two parts for parallel submission")
    if args.group_manifest.exists():
        old = json.loads(args.group_manifest.read_text(encoding="utf-8"))
        if old.get("status") not in {"complete", "partial", "failed", "cancelled"}:
            raise RuntimeError(f"An active parallel group already exists: {old.get('status')}")

    chunks = [[] for _ in range(min(args.parts, len(pending)))]
    for index, row in enumerate(pending):
        chunks[index % len(chunks)].append(row)
    args.input_dir.mkdir(parents=True, exist_ok=True)
    part_paths: list[tuple[int, Path, list[dict]]] = []
    for index, chunk in enumerate(chunks, start=1):
        path = args.input_dir / f"part_{index:02d}.jsonl"
        build_part(path, chunk, model)
        part_paths.append((index, path, chunk))

    results: list[dict] = []
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=len(part_paths)) as pool:
        futures = {
            pool.submit(submit_part, base, key, model, index, path): index
            for index, path, _ in part_paths
        }
        for future in as_completed(futures):
            index = futures[future]
            try:
                result = future.result()
                results.append(result)
                print(
                    f"PART_SUBMITTED part={index} id={result['batch_id']} "
                    f"requests={result['requests']} status={result['status']}",
                    flush=True,
                )
            except Exception as exc:
                errors.append(f"part_{index:02d}: {type(exc).__name__}: {exc}")
                print(f"PART_FAILED part={index} error={errors[-1]}", flush=True)

    results.sort(key=lambda item: item["part"])
    manifest = {
        "generator_version": GENERATOR_VERSION,
        "prompt_version": PROMPT_VERSION,
        "prompt_hash": PROMPT_HASH,
        "input": str(args.input.resolve()),
        "input_sha256": file_sha256(args.input),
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
        "parts_requested": len(chunks),
        "parts_submitted": len(results),
        "parts": results,
        "submit_errors": errors,
        "submitted_at": now(),
        "status": "submitted" if not errors else "partial_submit",
    }
    write_json(args.group_manifest, manifest)
    print(
        f"PARALLEL_SUBMIT status={manifest['status']} parts={len(results)}/{len(chunks)} "
        f"requests={len(pending)}"
    )
    return 0 if not errors else 2


def fetch_status(base: str, key: str, item: dict) -> dict:
    batch = api_json(base, key, "GET", f"/batches/{item['batch_id']}")
    return {
        "part": item["part"],
        "batch_id": item["batch_id"],
        "status": batch.get("status"),
        "request_counts": batch.get("request_counts"),
        "output_file_id": batch.get("output_file_id"),
        "error_file_id": batch.get("error_file_id"),
    }


def status_parallel(args: argparse.Namespace) -> int:
    key, base, _ = config(args.env_file)
    manifest = json.loads(args.group_manifest.read_text(encoding="utf-8"))
    with ThreadPoolExecutor(max_workers=len(manifest["parts"])) as pool:
        futures = {pool.submit(fetch_status, base, key, item): item["part"] for item in manifest["parts"]}
        statuses = [future.result() for future in as_completed(futures)]
    statuses.sort(key=lambda item: item["part"])
    manifest["parts"] = statuses
    manifest["last_checked_at"] = now()
    write_json(args.group_manifest, manifest)
    for item in statuses:
        print(f"PART_STATUS part={item['part']} id={item['batch_id']} status={item['status']} counts={item['request_counts']}")
    return 0


def download_file(base: str, key: str, file_id: str) -> bytes:
    request = __import__("urllib.request", fromlist=["Request"]).Request(
        base.rstrip("/") + f"/files/{file_id}/content",
        method="GET",
        headers={"Authorization": f"Bearer {key}"},
    )
    with __import__("urllib.request", fromlist=["urlopen"]).urlopen(request, timeout=300) as response:
        return response.read()


def collect_parallel(args: argparse.Namespace) -> int:
    key, base, model = config(args.env_file)
    manifest = json.loads(args.group_manifest.read_text(encoding="utf-8"))
    if not manifest.get("parts"):
        raise ValueError("Parallel manifest has no parts")
    # Refresh statuses before collecting.
    statuses = [fetch_status(base, key, item) for item in manifest["parts"]]
    manifest["parts"] = sorted(statuses, key=lambda item: item["part"])
    if any(item["status"] != "completed" for item in statuses):
        manifest["status"] = "waiting"
        manifest["last_checked_at"] = now()
        write_json(args.group_manifest, manifest)
        print("PARALLEL_NOT_READY", [(x["part"], x["status"]) for x in manifest["parts"]])
        return 3

    source_rows = {row["example_id"]: row for row in read_jsonl(args.input)}
    existing_rows = read_jsonl(args.output) if args.output.exists() else []
    output_map = {row["example_id"]: row for row in existing_rows if row.get("status") == "ok"}
    if len(output_map) != len(existing_rows):
        raise ValueError("Existing output contains failed or duplicate rows")
    batch_rows: dict[str, dict] = {}
    failures: list[dict] = []
    for item in manifest["parts"]:
        content = download_file(base, key, item["output_file_id"])
        for line in content.decode("utf-8").splitlines():
            if not line.strip():
                continue
            result = json.loads(line)
            example_id = result.get("custom_id", "").removeprefix("rationale-")
            response = result.get("response") or {}
            body = response.get("body") or {}
            rationale = extract_text(body)
            if response.get("status_code") == 200 and rationale and example_id in source_rows:
                if example_id in batch_rows or example_id in output_map:
                    raise ValueError(f"Duplicate rationale result: {example_id}")
                usage = body.get("usage", {}) or {}
                batch_rows[example_id] = {
                    "example_id": example_id,
                    "gold_labels_json": json.dumps(source_rows[example_id]["labels"], ensure_ascii=False, sort_keys=True),
                    "prompt_hash": PROMPT_HASH,
                    "generator_version": GENERATOR_VERSION,
                    "generated_at": now(),
                    "status": "ok",
                    "rationale": " ".join(rationale.split()),
                    "teacher_model": body.get("model") or model,
                    "requested_model": model,
                    "response_id": body.get("id", ""),
                    "response_status": body.get("status", ""),
                    "input_tokens": usage.get("input_tokens"),
                    "output_tokens": usage.get("output_tokens"),
                    "total_tokens": usage.get("total_tokens"),
                    "attempts": 1,
                }
            else:
                failures.append({
                    "example_id": example_id,
                    "status": "failed",
                    "error": result.get("error") or {"status_code": response.get("status_code")},
                })

    merged = {**output_map, **batch_rows}
    if set(merged) != set(source_rows):
        missing = sorted(set(source_rows) - set(merged))
        manifest["status"] = "partial"
        manifest["missing_ids"] = missing[:100]
        manifest["missing_count"] = len(missing)
        manifest["collect_failures"] = failures
        write_json(args.group_manifest, manifest)
        print(f"PARALLEL_PARTIAL collected={len(merged)}/{len(source_rows)} missing={len(missing)}")
        return 2

    args.output.parent.mkdir(parents=True, exist_ok=True)
    ordered = [merged[row["example_id"]] for row in source_rows.values()]
    args.output.write_text(
        "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in ordered),
        encoding="utf-8",
    )
    args.log.parent.mkdir(parents=True, exist_ok=True)
    with args.log.open("a", encoding="utf-8", newline="\n") as log:
        for row in batch_rows.values():
            log.write(json.dumps({k: v for k, v in row.items() if k != "rationale"}, ensure_ascii=False) + "\n")
        for failure in failures:
            log.write(json.dumps(failure, ensure_ascii=False) + "\n")
    manifest.update(
        {
            "status": "complete" if not failures else "partial",
            "rows_completed_total": len(merged),
            "collected_new": len(batch_rows),
            "collect_failures": failures,
            "collected_at": now(),
        }
    )
    write_json(args.group_manifest, manifest)
    print(f"PARALLEL_COLLECTED status={manifest['status']} new={len(batch_rows)} total={len(merged)}")
    return 0 if not failures else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["cancel-current", "submit", "status", "collect"])
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--current-manifest", type=Path, default=DEFAULT_CURRENT_MANIFEST)
    parser.add_argument("--group-manifest", type=Path, default=DEFAULT_GROUP_MANIFEST)
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--parts", type=int, default=8)
    args = parser.parse_args()
    if args.command == "cancel-current":
        return cancel_current(args)
    if args.command == "submit":
        return submit_parallel(args)
    if args.command == "status":
        return status_parallel(args)
    return collect_parallel(args)


if __name__ == "__main__":
    raise SystemExit(main())
