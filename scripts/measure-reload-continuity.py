#!/usr/bin/env python3
import argparse
import json
import statistics
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--url", required=True)
p.add_argument("--duration", type=float, default=20)
p.add_argument("--interval", type=float, default=0.2)
p.add_argument("--output", required=True)
p.add_argument("--reload-timestamp", default=None)
args = p.parse_args()

records = []
deadline = time.monotonic() + args.duration
while time.monotonic() < deadline:
    started = time.time()
    started_iso = datetime.fromtimestamp(started, timezone.utc).isoformat()
    status = None
    error = None
    body_ok = False
    try:
        with urllib.request.urlopen(args.url, timeout=3) as r:
            status = r.status
            body = r.read().decode("utf-8", "replace")
            body_ok = '"status": "ok"' in body
    except Exception as exc:
        error = repr(exc)
    elapsed_ms = (time.time() - started) * 1000
    records.append({
        "request_started_at": started_iso,
        "request_completed_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "body_ok": body_ok,
        "error": error,
        "elapsed_ms": round(elapsed_ms, 3),
    })
    time.sleep(args.interval)

latencies = [r["elapsed_ms"] for r in records if r["status"] == 200 and r["body_ok"]]
summary = {
    "total_requests": len(records),
    "successful_requests": len(latencies),
    "failed_requests": len(records) - len(latencies),
    "connection_errors": sum(1 for r in records if r["error"]),
    "min_ms": min(latencies) if latencies else None,
    "median_ms": statistics.median(latencies) if latencies else None,
    "max_ms": max(latencies) if latencies else None,
    "requests": records,
}
if args.reload_timestamp:
    reload_time = datetime.fromisoformat(args.reload_timestamp.replace("Z", "+00:00"))
    summary["reload_timestamp_utc"] = reload_time.isoformat()
    before = [r for r in records if datetime.fromisoformat(r["request_completed_at"]) < reload_time]
    after = [r for r in records if datetime.fromisoformat(r["request_completed_at"]) >= reload_time]
    summary["requests_completed_before_reload"] = len(before)
    summary["requests_completed_during_and_after_reload"] = len(after)
    summary["failed_before_reload"] = sum(1 for r in before if r["status"] != 200 or not r["body_ok"])
    summary["failed_during_and_after_reload"] = sum(1 for r in after if r["status"] != 200 or not r["body_ok"])
Path(args.output).write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps({k: v for k, v in summary.items() if k != "requests"}, indent=2))
raise SystemExit(0 if summary["failed_requests"] == 0 else 1)
