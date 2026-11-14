#!/usr/bin/env python3
"""Compile and execute Flock Lab contract checks in native NetLogo 6.4.0."""
import argparse
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(os.environ.get("NETLOGO_HOME", str(Path.home() / ".local/share/netlogo/NetLogo-6.4.0-64")))
ALL_TESTS = [
    "setup-five-leaders", "handover-continuity", "fixed-step-motion",
    "exact-auto-schedule", "configuration-reschedule", "single-promotion", "live-population-resize",
    "presets-preserve-seed", "recovery-states", "full-csv-export",
    "deterministic-seed", "full-history-retention", "finite-caps-bounds",
]

REVIEW_TESTS = [
    "separation-repels", "recovery-includes-disruption", "bounded-nonwrapping-world",
    "metrics-do-not-change-trajectory", "handover-after-cross-role-promotions",
    "baseline-window-uses-time-not-row-count", "flocking-control-preserves-handover-schedule",
    "samples-retain-settings-and-original-seed",
]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", default="setup-five-leaders",
                        help="named contract check or 'all' to run the full acceptance suite")
    args = parser.parse_args()
    if not (RUNTIME / "lib/app").is_dir():
        raise SystemExit(f"NetLogo runtime not found: {RUNTIME}")
    if args.test != "all" and args.test not in ALL_TESTS + REVIEW_TESTS:
        raise SystemExit(f"unknown test: {args.test}; choose one of {', '.join(ALL_TESTS + REVIEW_TESTS)} or all")
    scratch = Path(os.environ.get("TMPDIR", str(Path.home() / ".hermes/cache/scratch")))
    build = scratch / "flocklab-netlogo-test-classes"
    build.mkdir(parents=True, exist_ok=True)
    jars = f"{RUNTIME}/lib/app/*"
    subprocess.run(["javac", "--release", "17", "-cp", jars, "-d", str(build),
                    str(ROOT / "tests/NetLogoTests.java"),
                    str(ROOT / "tests/ReviewRegressions.java")], check=True)
    selected_tests = ALL_TESTS + REVIEW_TESTS if args.test == "all" else [args.test]
    for test in selected_tests:
        subprocess.run(["java", "-Xmx1g", "-Djava.awt.headless=true",
                        f"-Dnetlogo.extensions.dir={RUNTIME}/extensions",
                        "-cp", f"{build}{os.pathsep}{jars}",
                        "ReviewRegressions" if test in REVIEW_TESTS else "NetLogoTests",
                        str(ROOT / "FlockLab.nlogo"), test], cwd=ROOT, check=True)
    if args.test == "all":
        subprocess.run([os.environ.get("PYTHON", "python3"),
                        str(ROOT / "tests/test_experiment_runner.py")], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
