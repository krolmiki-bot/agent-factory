import shutil
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

from .cli import main
from .state import read_events


def fixed_clock():
    return datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def play(run, recorded):
    if run.is_symlink():
        run.unlink()
    elif run.exists():
        shutil.rmtree(run)

    command = partial(main, clock=fixed_clock)

    def step(name, *options, expected=0):
        result = command([name, "--run", str(run), *options])
        if result != expected:
            raise RuntimeError(f"Demo step {name} returned {result}, expected {expected}")

    def message(name):
        print((recorded / f"{name}.md").read_text(encoding="utf-8").strip())

    print("Recorded demo (synthetic)")
    message("brief")
    step("new", "--task", "review-refunds-above-limit")
    step("build", "--sha", "sha1", expected=2)
    step("gate", "--result", "red", "--sha", "base")
    message("build")
    step("build", "--sha", "sha1")
    step("gate", "--result", "green", "--sha", "sha1")
    message("review")
    step("review", "--reviewer", "sceptic", "--verdict", "fail", "--sha", "sha1",
         "--reason", "Split same-day refunds bypass the approval limit.")
    step("review", "--reviewer", "second", "--verdict", "pass", "--sha", "sha1")
    step("merge", "--sha", "sha1", expected=2)
    message("fix")
    step("build", "--sha", "sha2")
    step("review", "--reviewer", "sceptic", "--verdict", "pass", "--sha", "sha1", expected=2)
    step("gate", "--result", "green", "--sha", "sha2")
    step("review", "--reviewer", "sceptic", "--verdict", "pass", "--sha", "sha2")
    step("review", "--reviewer", "second", "--verdict", "pass", "--sha", "sha2")
    step("merge", "--sha", "sha2")

    events = read_events(run)
    merged = events[-1]
    refusals = sum(event["result"] == "refused" for event in events)
    print(f"Rounds: {merged['round']}")
    print(f"Refusals: {refusals}")
    print("First pass: " + ("yes" if merged["round"] == 1 else "no"))


if __name__ == "__main__":
    play(Path("out/demo-run"), Path("demo/recorded"))
