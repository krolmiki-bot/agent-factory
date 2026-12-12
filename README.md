# Agent Factory

Agent Factory helps coding teams require a failing check before a build and passing reviews on the exact build they merge.

```mermaid
flowchart LR
    Brief --> Red[Red gate] --> Build --> Green[Green gate] --> Review[Required reviews] --> Merge
    Review -->|New build| Build
```

## Quickstart

Run `make quickstart` with Python 3.9+ on macOS or Linux. The demo runs locally with recorded agent messages and uses no live model calls.

Local clone and quickstart took 0.088 s on an Apple laptop on 2026-12-13.
From the repository root, run `tmp=$(mktemp -d) && time (git clone -q . "$tmp/repo" && make -s -C "$tmp/repo" quickstart)`.

## Use it in your project

1. Copy the files in `templates/` into your project and keep this repository available as the CLI.
2. Fill in the brief, adapt `gate.sh` to check its acceptance criteria, and run it before changing code to capture a red result.
3. From this repository, run the phases with `python3 -m factory` and the same absolute `--run` path. Record the brief, red gate, build SHA, green gate and each review before recording the merge.

## Commands

| `python3 -m factory COMMAND --run DIR` | Options |
| --- | --- |
| `new` | `--task SLUG [--reviewers a,b]` |
| `gate` | `--result red\|green --sha SHA` |
| `build` | `--sha SHA` |
| `review` | `--reviewer NAME --verdict pass\|fail --sha SHA [--reason TEXT]` |
| `merge` | `--sha SHA` |
| `status` | Show the current phase, round, SHA and passing reviewers. |

## Limits

- `events.jsonl` is a plain file. Anyone who can edit it can forge an approval. There are no signatures or tamper detection, so the tool assumes trusted operators.
- Build, gate and merge events use the command name as the actor. They do not identify a person. The commands record supplied evidence, and `merge` records a decision in the log.
- A reviewer can change their verdict on the same SHA. Their latest verdict counts. Each new build opens a fresh review round.
