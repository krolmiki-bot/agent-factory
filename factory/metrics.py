"""Reproduce the measurements from the frozen review records."""

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
from collections import Counter
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[1]
COLUMNS = [
    "id", "source", "week", "hours_open_to_merge", "rounds", "first_pass",
    "gate_red_before_build", "lines_changed",
]
ISO_WEEK = re.compile(r"([0-9]{4})-W([0-9]{2})")
HOURS = re.compile(r"[0-9]+\.[0-9]")


def verified_data(directory):
    manifest = (directory / "manifest.sha256").read_text(encoding="ascii")
    if not re.fullmatch(r"[a-f0-9]{64}  runs\.csv\n", manifest):
        raise ValueError("invalid runs.csv checksum manifest")
    data = (directory / "runs.csv").read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest[:64]:
        raise ValueError("runs.csv checksum does not match the manifest")
    return data


def round_half_up(value, quantum):
    return value.quantize(Decimal(quantum), rounding=ROUND_HALF_UP)


def measure(data):
    rows = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
    if next(rows, None) != COLUMNS:
        raise ValueError("unexpected runs.csv header")

    rounds = []
    hours_open = []
    lines_changed = []
    first_pass = gate_red_recorded = 0
    for row_number, row in enumerate(rows, start=2):
        if len(row) != len(COLUMNS):
            raise ValueError(f"runs.csv row {row_number}: expected {len(COLUMNS)} columns")
        run_id, source, week, hours, verdicts, passed, gate_red, lines = row
        if source != "client" or passed not in ("yes", "no") or gate_red not in ("yes", "unknown"):
            raise ValueError(f"runs.csv row {row_number}: invalid enum value")
        if run_id != str(row_number - 1) or not re.fullmatch(r"[1-9][0-9]*", verdicts):
            raise ValueError(f"runs.csv row {row_number}: invalid ID or verdict count")
        if not re.fullmatch(r"[0-9]+", lines):
            raise ValueError(f"runs.csv row {row_number}: invalid line count")
        iso_week = ISO_WEEK.fullmatch(week)
        if not iso_week:
            raise ValueError(f"runs.csv row {row_number}: invalid ISO week")
        try:
            year, week_number = map(int, iso_week.groups())
            date.fromisocalendar(year, week_number, 1)
        except ValueError:
            raise ValueError(f"runs.csv row {row_number}: invalid ISO week") from None
        if not HOURS.fullmatch(hours):
            raise ValueError(f"runs.csv row {row_number}: invalid hours to merge")

        rounds.append(int(verdicts))
        hours_open.append(Decimal(hours))
        lines_changed.append(int(lines))
        first_pass += passed == "yes"
        gate_red_recorded += gate_red == "yes"

    runs = len(rounds)
    if not runs:
        raise ValueError("runs.csv contains no review records")
    return {
        "runs": runs,
        "first_pass": first_pass,
        "first_pass_rate_pct": int(round_half_up(Decimal(first_pass * 100) / runs, "1")),
        "rounds_distribution": {str(count): total for count, total in Counter(rounds).items()},
        "rounds_mean": float(round_half_up(Decimal(sum(rounds)) / runs, "0.01")),
        "rounds_max": max(rounds),
        "median_hours_open_to_merge": float(round_half_up(median(hours_open), "0.1")),
        "gate_red_recorded": gate_red_recorded,
        "median_lines_changed": median(lines_changed),
    }


def write_metrics(path, metrics):
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
    )
    temporary = Path(stream.name)
    try:
        with stream:
            json.dump(metrics, stream, indent=2, sort_keys=True)
            stream.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None, *, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-data", action="store_true", help="verify the data checksum only")
    args = parser.parse_args(argv)
    try:
        data = verified_data(root / "data")
        if args.check_data:
            print("runs.csv: OK")
            return 0
        metrics = measure(data)
        write_metrics(root / "results" / "metrics.json", metrics)
    except (OSError, ValueError, csv.Error) as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 2

    runs = metrics["runs"]
    print(f"Runs: {runs}")
    print(f"Clean first-pass reviews: {metrics['first_pass']}/{runs} ({metrics['first_pass_rate_pct']}%)")
    print(f"Recorded verdicts per run: mean {metrics['rounds_mean']:.2f}, max {metrics['rounds_max']}")
    distribution = metrics["rounds_distribution"]
    four_or_more = sum(total for count, total in distribution.items() if int(count) >= 4)
    print(
        f"Runs by verdict count: 1 = {distribution.get('1', 0)}, "
        f"2 = {distribution.get('2', 0)}, 3 = {distribution.get('3', 0)}, 4+ = {four_or_more}"
    )
    print(f"Median time from PR opening to merge: {metrics['median_hours_open_to_merge']:.1f} hours")
    print(f"Median lines changed: {metrics['median_lines_changed']:g}")
    print(f"PR descriptions mentioning a red (failing) check: {metrics['gate_red_recorded']}/{runs}")
    print("Wrote results/metrics.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
