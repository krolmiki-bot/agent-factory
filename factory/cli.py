import argparse
import fcntl
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .state import Refused, State, append_event, read_events


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="python3 -m factory", description="Record and enforce a review workflow."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("new", "gate", "build", "review", "merge", "status"):
        command = commands.add_parser(name)
        command.add_argument("--run", type=Path, required=True)
        if name in ("gate", "build", "review", "merge"):
            command.add_argument("--sha", required=True)
        if name == "new":
            command.add_argument("--task", required=True)
            command.add_argument(
                "--reviewers",
                default="sceptic,second",
                help="comma-separated names of required reviewers (default: %(default)s)",
            )
        elif name == "gate":
            command.add_argument("--result", choices=("red", "green"), required=True)
        elif name == "review":
            command.add_argument("--reviewer", required=True)
            command.add_argument("--verdict", choices=("pass", "fail"), required=True)
            command.add_argument("--reason", default="")
    return parser.parse_args(argv)


def utc_now():
    return datetime.now(timezone.utc)


def create_run(config, args):
    if config.exists():
        raise Refused("a brief already exists for this run")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.task):
        raise Refused("use a task slug with lowercase letters, digits and hyphens")

    reviewers = [name.strip() for name in args.reviewers.split(",")]
    if (
        len(reviewers) < 2
        or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) for name in reviewers)
        or len(set(reviewers)) != len(reviewers)
    ):
        raise Refused("provide at least two distinct reviewer names separated by commas")

    pending = config.with_suffix(".tmp")
    pending.write_text(
        json.dumps({"task": args.task, "reviewers": reviewers}, indent=2) + "\n",
        encoding="utf-8",
    )
    pending.replace(config)


def transition(args, state, reviewers):
    """Return the event result, its round and the message to print."""
    if state.phase == "merge":
        raise Refused("this run has already merged")
    if not args.sha or any(character.isspace() for character in args.sha):
        raise Refused("provide a SHA without spaces")

    if args.command == "gate":
        if state.round == 0 and args.result == "green":
            raise Refused("the gate passes before any code exists, so it checks nothing")
        if state.round and args.sha != state.sha:
            raise Refused("the gate result must match the latest build SHA")
        return args.result, state.round, f"Gate {args.result} on {args.sha}"

    if args.command == "build":
        if not state.red_before_build:
            raise Refused("record a red gate before building")
        if args.sha == state.sha:
            raise Refused("this SHA is already the current build")
        return "built", state.round + 1, f"Built {args.sha}"

    if args.command == "review":
        if not state.sha:
            raise Refused("record a build before reviewing")
        if args.sha != state.sha:
            raise Refused("approval for an old version")
        if not state.green:
            raise Refused("record a green gate for this SHA before reviewing")
        if args.reviewer not in reviewers:
            raise Refused(f"{args.reviewer} is not a required reviewer")
        message = f"review round {state.round}: {args.reviewer} {args.verdict}"
        if args.reason:
            message += f" — {args.reason}"
        return args.verdict, state.round, message

    if args.sha != state.sha:
        raise Refused("merge must target the latest build SHA")
    if not state.green:
        raise Refused("merge requires a green gate for this SHA")
    missing = [name for name in reviewers if name not in state.passed]
    if missing:
        raise Refused("quorum missing passing reviews from " + ", ".join(missing))
    return "merged", state.round, f"MERGED {args.sha}"


def run_command(args, clock):
    config = args.run / "run.json"
    state = State()
    actor = getattr(args, "reviewer", args.command)
    sha = getattr(args, "sha", "")
    try:
        for event in read_events(args.run):
            state.apply(event)
        if args.command == "new":
            create_run(config, args)
            result, round_number, message = "created", 0, f"Brief: {args.task}"
        else:
            if not config.exists():
                raise Refused("create a brief for this run first")
            reviewers = json.loads(config.read_text(encoding="utf-8"))["reviewers"]
            if args.command == "status":
                passed = ", ".join(state.passed) or "none"
                print(
                    f"phase: {state.phase}\nround: {state.round}\n"
                    f"sha: {state.sha or 'none'}\npassed: {passed}"
                )
                return 0
            result, round_number, message = transition(args, state, reviewers)
    except Refused as error:
        append_event(
            args.run, clock, actor, args.command, sha, "refused", state.round, str(error)
        )
        print(f"REFUSED: {error}")
        return 2

    append_event(
        args.run, clock, actor, args.command, sha, result, round_number,
        getattr(args, "reason", ""),
    )
    print(message)
    return 0


def main(argv=None, *, clock=utc_now):
    args = parse_args(argv)
    args.run.mkdir(parents=True, exist_ok=True)
    # Serialize replay, validation and append for commands targeting the same run.
    with (args.run / ".lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return run_command(args, clock)
