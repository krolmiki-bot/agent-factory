import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

from factory.cli import main
from factory.demo import play
from factory.state import read_events


STAMP = datetime(2026, 2, 1, 9, 0, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.run_dir = Path(temporary.name) / "run"

    def call(self, command, *args, expected=0):
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = main(
                [command, "--run", str(self.run_dir), *args], clock=lambda: STAMP
            )
        self.assertEqual(code, expected, stream.getvalue())
        return stream.getvalue()

    def new(self, *args):
        return self.call("new", "--task", "validate-import", *args)

    def red(self, sha="base", expected=0):
        return self.call("gate", "--result", "red", "--sha", sha, expected=expected)

    def green(self, sha="sha1", expected=0):
        return self.call("gate", "--result", "green", "--sha", sha, expected=expected)

    def build(self, sha="sha1", expected=0):
        return self.call("build", "--sha", sha, expected=expected)

    def review(self, reviewer, verdict="pass", sha="sha1", *, expected=0, reason=None):
        options = ["--reviewer", reviewer, "--verdict", verdict, "--sha", sha]
        if reason is not None:
            options.extend(["--reason", reason])
        return self.call("review", *options, expected=expected)

    def merge(self, sha="sha1", expected=0):
        return self.call("merge", "--sha", sha, expected=expected)

    def built(self):
        self.new()
        self.red()
        self.build()

    def test_new_defaults(self):
        self.new()
        config = json.loads((self.run_dir / "run.json").read_text())
        self.assertEqual(config, {"task": "validate-import", "reviewers": ["sceptic", "second"]})

    def test_custom_reviewers_control_quorum(self):
        self.new("--reviewers", "alpha, beta")
        self.red()
        self.build()
        self.green()
        self.review("sceptic", expected=2)
        self.review("alpha")
        self.merge(expected=2)
        self.review("beta")
        self.assertEqual(self.merge(), "MERGED sha1\n")

    def test_refuse_duplicate_reviewer_names(self):
        self.assertIn("distinct reviewer names", self.call(
            "new", "--task", "example", "--reviewers", "sceptic,sceptic", expected=2
        ))
        self.assertFalse((self.run_dir / "run.json").exists())

    def test_refuse_empty_reviewer_list(self):
        self.assertIn("distinct reviewer names", self.call(
            "new", "--task", "example", "--reviewers", "", expected=2
        ))

    def test_refuse_single_reviewer(self):
        output = self.call(
            "new", "--task", "example", "--reviewers", "sceptic", expected=2
        )
        self.assertIn("REFUSED: provide at least two distinct reviewer names", output)
        self.assertFalse((self.run_dir / "run.json").exists())
        self.assertEqual(read_events(self.run_dir)[-1]["result"], "refused")

    def test_refuse_invalid_task_slug(self):
        self.assertIn("task slug", self.call("new", "--task", "../example", expected=2))

    def test_refuse_new_when_brief_exists(self):
        self.new()
        self.assertIn("brief already exists", self.call(
            "new", "--task", "second-task", expected=2
        ))
        self.assertEqual(json.loads((self.run_dir / "run.json").read_text())["task"], "validate-import")

    def test_refuse_build_without_red_gate(self):
        self.new()
        self.assertIn("record a red gate before building", self.build(expected=2))

    def test_refuse_gate_green_before_build(self):
        self.new()
        self.assertIn("the gate passes before any code exists", self.green(expected=2))
        self.build(expected=2)

    def test_refuse_stale_sha_approval(self):
        self.built()
        self.green()
        self.build("sha2")
        self.assertIn("approval for an old version", self.review("sceptic", expected=2))

    def test_refuse_merge_without_quorum(self):
        self.built()
        self.green()
        self.review("sceptic")
        self.assertIn("quorum missing passing reviews from second", self.merge(expected=2))

    def test_new_build_invalidates_approvals(self):
        self.built()
        self.green()
        self.review("sceptic")
        self.review("second")
        self.build("sha2")
        self.assertIn("passed: none", self.call("status"))
        self.green("sha2")
        self.review("sceptic", sha="sha2")
        self.assertIn("second", self.merge("sha2", expected=2))
        self.review("second", sha="sha2")
        self.assertEqual(self.merge("sha2"), "MERGED sha2\n")

    def test_fail_verdict_blocks_merge(self):
        self.built()
        self.green()
        self.review("sceptic")
        self.review("second")
        output = self.review("sceptic", "fail", reason="Missing boundary check")
        self.assertIn("Missing boundary check", output)
        self.assertIn("quorum missing passing reviews from sceptic", self.merge(expected=2))
        events = read_events(self.run_dir)
        self.assertEqual(events[-2]["reason"], "Missing boundary check")

    def test_unknown_reviewer_is_refused(self):
        self.built()
        self.green()
        self.assertIn("not a required reviewer", self.review("observer", expected=2))

    def test_refusal_writes_event_and_returns_exit_two(self):
        self.new()
        result = subprocess.run(
            [sys.executable, "-m", "factory", "build", "--run", str(self.run_dir),
             "--sha", "sha1"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, "")
        event = read_events(self.run_dir)[-1]
        self.assertEqual(event["result"], "refused")
        self.assertEqual(event["sha"], "sha1")
        self.assertEqual(result.stdout.strip(), "REFUSED: " + event["reason"])

    def test_refuse_corrupted_event_log_with_line_number(self):
        self.new()
        journal = self.run_dir / "events.jsonl"
        first_event = journal.read_bytes()
        for bad_line in (b"\n", b"{", b"[]\n", b"{}\n", b"\xff\n"):
            with self.subTest(bad_line=bad_line):
                journal.write_bytes(first_event + bad_line)
                result = subprocess.run(
                    [sys.executable, "-m", "factory", "status", "--run", str(self.run_dir)],
                    cwd=ROOT, capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stderr, "")
                self.assertEqual(result.stdout, "REFUSED: corrupted event log at line 2\n")
                contents = journal.read_bytes()
                self.assertTrue(contents.startswith(first_event + bad_line))
                refusal = json.loads(contents.split(b"\n")[-2])
                self.assertEqual(refusal["result"], "refused")
                self.assertEqual(refusal["reason"], "corrupted event log at line 2")

    def test_events_have_required_fields_and_injected_time(self):
        self.built()
        self.green()
        self.review("sceptic")
        events = read_events(self.run_dir)
        self.assertEqual(len(events), 5)
        for event in events:
            self.assertTrue({"at", "actor", "phase", "sha", "result"} <= event.keys())
            self.assertEqual(datetime.fromisoformat(event["at"]), STAMP)
        self.assertEqual(events[-1]["actor"], "sceptic")
        self.assertEqual(events[-1]["round"], 1)

    def test_review_needs_green_gate_on_current_build(self):
        self.built()
        self.assertIn("green gate", self.review("sceptic", expected=2))
        self.green()
        self.build("sha2")
        self.assertIn("green gate", self.review("sceptic", sha="sha2", expected=2))

    def test_review_before_build_is_refused(self):
        self.new()
        self.assertIn("record a build before reviewing", self.review("sceptic", expected=2))

    def test_gate_must_match_current_sha(self):
        self.built()
        self.assertIn("latest build SHA", self.green("base", expected=2))
        self.assertIn("green gate", self.review("sceptic", expected=2))

    def test_merge_requires_current_sha(self):
        self.built()
        self.green()
        self.review("sceptic")
        self.review("second")
        self.assertIn("latest build SHA", self.merge("base", expected=2))
        self.assertEqual(self.merge(), "MERGED sha1\n")

    def test_merge_requires_green_gate(self):
        self.built()
        self.assertIn("green gate", self.merge(expected=2))

    def test_red_gate_revokes_reviews_for_current_build(self):
        self.built()
        self.green()
        self.review("sceptic")
        self.review("second")
        self.red("sha1")
        self.assertIn("green gate", self.merge(expected=2))
        self.green()
        self.assertIn("quorum", self.merge(expected=2))

    def test_status_reports_current_state_without_writing(self):
        self.built()
        self.green()
        self.review("second")
        before = (self.run_dir / "events.jsonl").read_bytes()
        self.assertEqual(self.call("status"), "phase: review\nround: 1\nsha: sha1\npassed: second\n")
        self.assertEqual((self.run_dir / "events.jsonl").read_bytes(), before)

    def test_round_increases_for_each_new_build_even_if_sha_returns(self):
        self.built()
        self.green()
        self.review("sceptic")
        self.build("sha2")
        self.build()
        self.green()
        self.assertIn("review round 3", self.review("second"))
        self.assertIn("sceptic", self.merge(expected=2))

    def test_duplicate_build_does_not_change_round(self):
        self.built()
        self.build(expected=2)
        self.assertIn("round: 1", self.call("status"))

    def test_merge_is_terminal(self):
        self.built()
        self.green()
        self.review("sceptic")
        self.review("second")
        self.merge()
        self.assertIn("already merged", self.merge(expected=2))
        self.assertIn("already merged", self.build("sha2", expected=2))
        self.assertIn("phase: merge", self.call("status"))

    def test_refusal_without_brief_is_logged_and_new_can_follow(self):
        self.assertIn("create a brief", self.call("status", expected=2))
        self.new()
        self.assertEqual([event["result"] for event in read_events(self.run_dir)], ["refused", "created"])

    def test_demo_output_is_identical_on_two_runs(self):
        outputs = []
        journals = []
        for attempt in range(2):
            stream = io.StringIO()
            with redirect_stdout(stream):
                play(self.run_dir, ROOT / "demo" / "recorded")
            outputs.append(stream.getvalue())
            journals.append((self.run_dir / "events.jsonl").read_bytes())
            if attempt == 0:
                (self.run_dir / "old-output").touch()
        self.assertFalse((self.run_dir / "old-output").exists())
        self.assertEqual(*outputs)
        self.assertEqual(*journals)
        self.assertEqual(outputs[0].count("REFUSED"), 3)
        self.assertEqual(outputs[0].count("MERGED"), 1)
        self.assertIn("review round 1: sceptic fail", outputs[0])
        self.assertIn("review round 2: second pass", outputs[0])
        self.assertTrue(outputs[0].endswith("MERGED sha2\nRounds: 2\nRefusals: 3\nFirst pass: no\n"))
