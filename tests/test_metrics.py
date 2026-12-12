import csv
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from factory.metrics import main


HEADER = (
    "id", "source", "week", "hours_open_to_merge", "rounds", "first_pass",
    "gate_red_before_build", "lines_changed",
)


class MetricsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.data = self.root / "data"
        self.data.mkdir()
        self.csv_path = self.data / "runs.csv"
        self.result = self.root / "results" / "metrics.json"

    def freeze(self, rows, *, week="2026-W42"):
        with self.csv_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(HEADER)
            for run_id, (hours, rounds, passed, gate_red, lines) in enumerate(rows, start=1):
                writer.writerow((run_id, "client", week,
                                 hours, rounds, passed, gate_red, lines))
        digest = hashlib.sha256(self.csv_path.read_bytes()).hexdigest()
        (self.data / "manifest.sha256").write_text(f"{digest}  runs.csv\n", encoding="ascii")

    def invoke(self, *args, expected=0):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(list(args), root=self.root)
        self.assertEqual(code, expected, stderr.getvalue())
        return stdout.getvalue(), stderr.getvalue()

    def test_metrics_on_small_fixture(self):
        self.freeze([
            ("1.0", 1, "yes", "yes", 12),
            ("3.0", 3, "no", "unknown", 21),
        ])
        stdout, _ = self.invoke()
        self.assertIn("first-pass", stdout)
        self.assertIn("median", stdout.lower())
        self.assertIn("1 = 1, 2 = 0, 3 = 1, 4+ = 0", stdout)
        self.assertEqual(json.loads(self.result.read_bytes()), {
            "runs": 2,
            "first_pass": 1,
            "first_pass_rate_pct": 50,
            "rounds_distribution": {"1": 1, "3": 1},
            "rounds_mean": 2.0,
            "rounds_max": 3,
            "median_hours_open_to_merge": 2.0,
            "gate_red_recorded": 1,
            "median_lines_changed": 16.5,
        })

    def test_rounding_half_up_at_each_precision(self):
        self.freeze([
            ("0.0", 1, "yes", "yes", 1),
            *[("0.0", 1, "no", "unknown", 1)] * 3,
            *[("0.1", 1, "no", "unknown", 1)] * 3,
            ("0.1", 2, "no", "unknown", 1),
        ])
        self.invoke()
        metrics = json.loads(self.result.read_bytes())
        self.assertEqual(metrics["first_pass_rate_pct"], 13)  # 12.5%
        self.assertEqual(metrics["rounds_mean"], 1.13)  # 1.125 verdicts
        self.assertEqual(metrics["median_hours_open_to_merge"], 0.1)  # 0.05 hours

    def test_deterministic_output_and_sorted_json(self):
        self.freeze([("1.0", 1, "yes", "yes", 12)])
        first_output = self.invoke()
        first_result = self.result.read_bytes()
        self.assertEqual(self.invoke(), first_output)
        self.assertEqual(self.result.read_bytes(), first_result)
        keys = list(json.loads(first_result))
        self.assertEqual(keys, sorted(keys))

    def test_manifest_mismatch_refused_before_parsing(self):
        self.freeze([("1.0", 1, "yes", "yes", 12)])
        self.invoke()
        previous = self.result.read_bytes()
        self.csv_path.write_bytes(b"invalid CSV")
        for args in ((), ("--check-data",)):
            _, stderr = self.invoke(*args, expected=2)
            self.assertIn("checksum does not match", stderr)
        self.assertEqual(self.result.read_bytes(), previous)

    def test_free_text_in_enum_refused_even_with_valid_checksum(self):
        self.freeze([("1.0", 1, "review notes", "yes", 12)])
        _, stderr = self.invoke(expected=2)
        self.assertIn("invalid enum value", stderr)
        self.assertNotIn("review notes", stderr)
        self.assertFalse(self.result.exists())

    def test_invalid_week_or_hours_refused_even_with_valid_checksum(self):
        for week, hours, error in (
            ("2026-W01 notes", "1.0", "invalid ISO week"),
            ("2026-W1", "1.0", "invalid ISO week"),
            ("2025-W53", "1.0", "invalid ISO week"),
            ("2026-W01", "-1.0", "invalid hours to merge"),
            ("2026-W01", "1", "invalid hours to merge"),
            ("2026-W01", "1.00", "invalid hours to merge"),
            ("2026-W01", "1.0 notes", "invalid hours to merge"),
        ):
            with self.subTest(week=week, hours=hours):
                self.freeze([(hours, 1, "yes", "yes", 12)], week=week)
                _, stderr = self.invoke(expected=2)
                self.assertIn(error, stderr)
                self.assertNotIn("notes", stderr)
                self.assertFalse(self.result.exists())

    def test_check_data_verifies_without_writing_metrics(self):
        self.freeze([("1.0", 1, "yes", "yes", 12)])
        stdout, _ = self.invoke("--check-data")
        self.assertIn("runs.csv: OK", stdout)
        self.assertFalse(self.result.exists())
