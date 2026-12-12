# Agent Factory

Agent Factory helps coding teams require a failing check before a build and passing reviews on the exact build they merge.

```mermaid
flowchart LR
    Brief --> Red[Red gate] --> Build --> Green[Green gate] --> Review[Required reviews] --> Merge
    Review -->|New build| Build
```

## Quickstart

Run `make quickstart` with Python 3.9+ on macOS or Linux. The demo runs locally with recorded agent messages and uses no live model calls.

## Commands

Use `python3 -m factory COMMAND --run DIR` with the options below.

| Command | Options |
| --- | --- |
| `new` | `--task SLUG [--reviewers a,b]` |
| `gate` | `--result red\|green --sha SHA` |
| `build` | `--sha SHA` |
| `review` | `--reviewer NAME --verdict pass\|fail --sha SHA [--reason TEXT]` |
| `merge` | `--sha SHA` |
| `status` | Show the current phase, round, SHA and passing reviewers. |

The tool records outcomes in `events.jsonl`. Each new build opens a fresh review round.
Keep the run directory writable only by trusted operators. Commands record supplied evidence, and `merge` records a decision in the log.
