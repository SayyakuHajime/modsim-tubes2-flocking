#!/usr/bin/env python3
"""Run matched-seed NetLogo experiments at 5, 15 and 30 seconds."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(os.environ.get("NETLOGO_HOME", str(Path.home() / ".local/share/netlogo/NetLogo-6.4.0-64")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=ROOT / "FlockLab.nlogo")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "runs" / f"matched-{uuid.uuid4().hex[:8]}")
    parser.add_argument("--seeds", default="101,202,303",
                        help="comma-separated explicit seeds; each seed runs under all three intervals")
    parser.add_argument("--duration-seconds", type=int, default=60)
    parser.add_argument("--population", type=int, default=30)
    parser.add_argument("--intervals", default="5,15,30",
                        help="comma-separated handover intervals in seconds")
    parser.add_argument("--preset", choices=["balanced", "close", "loose"], default="balanced")
    args = parser.parse_args()
    if not (RUNTIME / "lib/app").is_dir():
        raise SystemExit(f"NetLogo runtime not found: {RUNTIME}")
    seeds = [part.strip() for part in args.seeds.split(",") if part.strip()]
    if not seeds:
        raise SystemExit("at least one explicit seed is required")
    try:
        parsed_seeds = [int(seed) for seed in seeds]
    except ValueError as exc:
        raise SystemExit(f"invalid seed list: {args.seeds}") from exc
    if len(set(parsed_seeds)) != len(parsed_seeds):
        raise SystemExit("seed values must be unique in one run")
    if args.duration_seconds <= 0:
        raise SystemExit("duration must be a positive number of seconds")
    if args.population < 30 or args.population > 300:
        raise SystemExit("population must be between 30 and 300")
    model = args.model.resolve()
    if not model.is_file():
        raise SystemExit(f"model not found: {model}")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    scratch = Path(os.environ.get("TMPDIR", str(Path.home() / ".hermes/cache/scratch")))
    build = scratch / "flocklab-experiment-classes"
    build.mkdir(parents=True, exist_ok=True)
    jars = f"{RUNTIME}/lib/app/*"
    subprocess.run(["javac", "--release", "17", "-cp", jars, "-d", str(build),
                    str(ROOT / "experiments/ExperimentRunner.java")], check=True)
    subprocess.run(["java", "-Xmx1g", "-Djava.awt.headless=true",
                    f"-Dnetlogo.extensions.dir={RUNTIME}/extensions",
                    "-cp", f"{build}{os.pathsep}{jars}", "ExperimentRunner", str(model), str(output),
                    ",".join(seeds), str(args.duration_seconds), str(args.population),
                    args.intervals, args.preset],
                   cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
