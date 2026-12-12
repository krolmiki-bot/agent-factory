import json
from dataclasses import dataclass, field
from pathlib import Path


class Refused(Exception):
    """The requested transition is outside the workflow."""


@dataclass
class State:
    phase: str = "brief"
    round: int = 0
    sha: str = ""
    red_before_build: bool = False
    green: bool = False
    reviews: dict = field(default_factory=dict)

    @property
    def passed(self):
        return sorted(
            name for name, verdict in self.reviews.items() if verdict == "pass"
        )

    def apply(self, event):
        phase = event["phase"]
        result = event["result"]
        if result == "refused" or phase == "new":
            return

        self.phase = phase
        if phase == "build":
            self.round = event["round"]
            self.sha = event["sha"]
            self.green = False
            self.reviews.clear()
        elif phase == "gate":
            if self.round == 0:
                self.red_before_build = True
            elif result == "red":
                self.green = False
                self.reviews.clear()
            else:
                self.green = True
        elif phase == "review":
            self.reviews[event["actor"]] = result


def read_events(run: Path):
    path = run / "events.jsonl"
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as journal:
        return [json.loads(line) for line in journal]


def append_event(run: Path, clock, actor, phase, sha, result, round_number, reason=""):
    event = {
        "at": clock().isoformat(),
        "actor": actor,
        "phase": phase,
        "sha": sha,
        "result": result,
        "round": round_number,
    }
    if reason:
        event["reason"] = reason
    with (run / "events.jsonl").open("a", encoding="utf-8") as journal:
        journal.write(json.dumps(event) + "\n")
