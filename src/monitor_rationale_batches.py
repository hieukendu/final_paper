"""Deep monitor for the parallel rationale Batch API group.

Writes one structured JSON record per poll and a final summary. The API key is
read from ``.env`` but never written to stdout or any log file.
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
from generate_rationales import DEFAULT_ENV_FILE, DEFAULT_OUTPUT, load_dotenv, read_jsonl, write_json  # noqa: E402
from run_rationale_batch import api_json, config  # noqa: E402
from run_parallel_rationale_batches import collect_parallel  # noqa: E402

DEFAULT_GROUP_MANIFEST = Path(r"D:\final_paper\huh\runs\teacher\parallel_manifest.json")
DEFAULT_STATUS_LOG = Path(r"D:\final_paper\huh\runs\teacher\parallel_status_log.jsonl")
DEFAULT_SUMMARY = Path(r"D:\final_paper\huh\runs\teacher\parallel_monitor_summary.json")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def inspect_part(base: str, key: str, part: dict) -> dict:
    started = time.monotonic()
    try:
        batch = api_json(base, key, "GET", f"/batches/{part['batch_id']}")
        counts = batch.get("request_counts") or {}
        return {
            "part": part["part"],
            "batch_id": part["batch_id"],
            "status": batch.get("status"),
            "request_counts": counts,
            "output_file_id": batch.get("output_file_id"),
            "error_file_id": batch.get("error_file_id"),
            "created_at_unix": batch.get("created_at"),
            "in_progress_at_unix": batch.get("in_progress_at"),
            "expires_at_unix": batch.get("expires_at"),
            "completed_at_unix": batch.get("completed_at"),
            "failed_at_unix": batch.get("failed_at"),
            "has_api_errors": bool(batch.get("errors")),
            "poll_error": None,
            "request_seconds": round(time.monotonic() - started, 3),
        }
    except Exception as exc:
        return {
            "part": part["part"],
            "batch_id": part["batch_id"],
            "status": "poll_error",
            "request_counts": {},
            "output_file_id": None,
            "error_file_id": None,
            "poll_error": f"{type(exc).__name__}: {exc}",
            "request_seconds": round(time.monotonic() - started, 3),
        }


def poll_once(base: str, key: str, parts: list[dict]) -> list[dict]:
    with ThreadPoolExecutor(max_workers=len(parts)) as pool:
        futures = [pool.submit(inspect_part, base, key, part) for part in parts]
        results = [future.result() for future in as_completed(futures)]
    return sorted(results, key=lambda item: item["part"])


def local_output_count(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(1 for _ in read_jsonl(path))


def append_log(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
        handle.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--group-manifest", type=Path, default=DEFAULT_GROUP_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--status-log", type=Path, default=DEFAULT_STATUS_LOG)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--duration-seconds", type=int, default=600)
    parser.add_argument("--interval-seconds", type=int, default=30)
    parser.add_argument("--collect-on-complete", action="store_true", default=True)
    args = parser.parse_args()
    if args.duration_seconds < 1 or args.interval_seconds < 1:
        raise ValueError("duration and interval must be positive")

    key, base, _ = config(args.env_file)
    start = time.monotonic()
    poll_index = 0
    last_parts: list[dict] = []
    final_reason = "duration_reached"
    while time.monotonic() - start < args.duration_seconds:
        poll_started = time.monotonic()
        manifest = json.loads(args.group_manifest.read_text(encoding="utf-8"))
        parts = manifest.get("parts", [])
        if not parts:
            raise ValueError("Parallel manifest has no parts")
        last_parts = poll_once(base, key, parts)
        poll_index += 1
        total = sum(int((item.get("request_counts") or {}).get("total", 0)) for item in last_parts)
        completed = sum(int((item.get("request_counts") or {}).get("completed", 0)) for item in last_parts)
        failed = sum(int((item.get("request_counts") or {}).get("failed", 0)) for item in last_parts)
        statuses = {item.get("status") for item in last_parts}
        record = {
            "event": "batch_poll",
            "poll_index": poll_index,
            "timestamp": utc_now(),
            "elapsed_seconds": round(time.monotonic() - start, 3),
            "poll_duration_seconds": round(time.monotonic() - poll_started, 3),
            "group_manifest_status": manifest.get("status"),
            "parts_total": len(last_parts),
            "parts_by_status": {status: sum(1 for item in last_parts if item.get("status") == status) for status in sorted(statuses)},
            "request_total": total,
            "request_completed": completed,
            "request_failed": failed,
            "local_output_rows": local_output_count(args.output),
            "parts": last_parts,
        }
        append_log(args.status_log, record)
        print(
            f"MONITOR poll={poll_index} elapsed={record['elapsed_seconds']:.0f}s "
            f"parts={record['parts_by_status']} requests={completed}/{total} failed={failed} "
            f"local={record['local_output_rows']}",
            flush=True,
        )
        if completed == total and total > 0 and all(item.get("status") == "completed" for item in last_parts):
            final_reason = "all_batches_completed"
            if args.collect_on_complete:
                collect_args = argparse.Namespace(
                    env_file=args.env_file,
                    input=Path(manifest["input"]),
                    output=Path(manifest["output"]),
                    log=Path(manifest["log"]),
                    group_manifest=args.group_manifest,
                )
                collect_code = collect_parallel(collect_args)
            else:
                collect_code = 0
            break
        remaining = args.duration_seconds - (time.monotonic() - start)
        if remaining <= 0:
            break
        time.sleep(min(args.interval_seconds, remaining))
    else:
        collect_code = 0

    summary = {
        "event": "monitor_finished",
        "finished_at": utc_now(),
        "polls": poll_index,
        "duration_seconds": round(time.monotonic() - start, 3),
        "reason": final_reason,
        "parts": last_parts,
        "local_output_rows": local_output_count(args.output),
        "status_log": str(args.status_log.resolve()),
    }
    write_json(args.summary, summary)
    print(
        f"MONITOR_DONE reason={final_reason} polls={poll_index} "
        f"duration={summary['duration_seconds']:.0f}s local={summary['local_output_rows']}",
        flush=True,
    )
    return locals().get("collect_code", 0)


if __name__ == "__main__":
    raise SystemExit(main())
