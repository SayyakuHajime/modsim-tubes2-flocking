#!/usr/bin/env python3
"""Real-runtime smoke test for matched-seed 5/15/30 s experiments."""
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "experiments" / "run_experiments.py"


def main():
    scratch = Path(os.environ.get("TMPDIR", Path.home() / ".hermes/cache/scratch"))
    scratch.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="flocklab-runner-smoke-", dir=scratch))
    try:
        result = subprocess.run([
            sys.executable, str(RUNNER), "--seeds", "314", "--duration-seconds", "50",
            "--population", "30", "--output", str(out)
        ], cwd=ROOT, text=True, capture_output=True)
        if result.returncode != 0:
            raise SystemExit(result.stdout + result.stderr)
        summary = out / "matched-seed-summary.csv"
        if not summary.is_file():
            raise AssertionError("runner did not create the summary CSV")
        with summary.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        if [int(row["interval_seconds"]) for row in rows] != [5, 15, 30]:
            raise AssertionError(f"expected all intervals once, got {rows}")
        expected_handovers = {5: 6, 15: 2, 30: 1}
        for row in rows:
            interval = int(row["interval_seconds"])
            if int(row["seed"]) != 314:
                raise AssertionError("matched conditions must use the same explicit seed")
            if int(row["handover_count"]) != expected_handovers[interval]:
                raise AssertionError(f"unexpected exact-tick handover count for {interval}s: {row}")
            stem = f"interval-{interval}-seed-314"
            for suffix in ("_timeseries.csv", "_events.csv", "_recovery.csv", "_metadata.csv"):
                if not (out / f"{stem}{suffix}").is_file():
                    raise AssertionError(f"missing experiment export {stem}{suffix}")
        summary_before = summary.read_bytes()
        repeat = subprocess.run([
            sys.executable, str(RUNNER), "--seeds", "314", "--duration-seconds", "50",
            "--population", "30", "--output", str(out)
        ], cwd=ROOT, text=True, capture_output=True)
        if repeat.returncode == 0:
            raise AssertionError("runner must refuse to overwrite a completed run")
        if summary.read_bytes() != summary_before:
            raise AssertionError("failed repeat must leave the completed summary unchanged")
        print("PASS matched-seed runner: intervals=5,15,30 seed=314 handovers=6,2,1; overwrite refused")
    finally:
        shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    main()
