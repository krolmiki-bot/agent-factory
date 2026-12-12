# Agent Factory

Agent Factory is a command-line workflow for software changes written by AI coding agents. It refuses to record a merge unless the same commit passed the gate and both reviews. The actual Git merge stays with a person.

## The problem

A team hands a coding task to an AI agent and gets back “done.” When someone asks what was checked, the team may struggle to show that the check failed before the fix, who reviewed the change, or whether the approved version is the one that was merged.

## The solution

### What it does

Write the brief, record a failing acceptance check before the build, then repeat the same check on the proposed commit. Two named reviewers must pass that version. Assign them independently: the CLI checks the recorded reviewer names, and it has no way to verify that two different people did the reviews or that they worked independently. A new build needs a fresh gate result and fresh reviews.

> **Recorded results.** 66 of 112 selected merged PRs passed the first AI reviewer's verdict without findings (59%). Median time from opening to merge was 0.9 hours. Reproduce these figures with `make metrics`.
> These figures describe selected changes from one project. They cannot establish that the workflow improved quality or speed.

![Demo output showing a refused merge, a refused stale approval, and a merge after both reviewers pass the fixed refund rule](docs/img/demo.png)
*The synthetic `make demo` replay catches a refund approval limit that split requests could bypass.*

## Process: before and after

### How it works

```mermaid
flowchart LR
    subgraph Today["Today"]
        direction TB
        T1["Give the agent a task"] --> T2["Agent reports done"]
        T2 --> T3["Piece together checks and approvals"]
        T3 --> T4["Merge"]
    end
    subgraph WithRepo["With this repo"]
        direction TB
        W1["Agree on a brief"] --> W2["Record a failed gate on the starting commit"]
        W2 --> W3["Build and pass the same gate"]
        W3 --> W4["Both reviewers pass the build commit"]
        W4 --> W5["Human merges after the CLI checks the record"]
        W4 -->|Fix changes commit| W3
    end
```

| Step | Today | With this repo | Who decides |
| --- | --- | --- | --- |
| Define done | Expectations live in chat | The brief lists observable outcomes | Human owner |
| Check the starting point | Checks often run after the change | Record the agreed gate failing before building | Gate commands, with the owner checking why it failed |
| Review | Feedback can refer to an earlier draft | Both reviewers give a verdict on the same commit | Assigned reviewers |
| Merge | The owner reconstructs what passed | The CLI checks the recorded gate and quorum on the current commit | The CLI permits recording, and a human performs the Git merge |

## Quickstart

With Python 3 and Make on macOS or Linux, run `make quickstart` from the repository root. It replays a recorded task locally. It needs no API key or paid calls.

Quickstart runs locally in under a second and makes no network calls (3 fresh-clone runs on an Apple laptop, 2026-12-13). To repeat the measurement, run from the repository root in Bash:

```bash
for run in 1 2 3; do
  tmp=$(mktemp -d)
  time (git clone -q . "$tmp/repo" && make -s -C "$tmp/repo" quickstart)
  rm -r "$tmp"
done
```

Use `python3 -m factory status --run out/demo-run` after running quickstart in your checkout to inspect the outcome. Run `make test` to verify the workflow.

## Use it in your project

1. Copy the files in [templates/](templates/) to your project and keep this repository available as the CLI.
2. Fill in the brief, adapt your copy of `gate.sh` to check the acceptance criteria, and capture the red result before changing code.
3. From this repository, use `python3 -m factory` with the same absolute `--run` path at each phase. Record the brief, red gate, build SHA, green gate and each review before recording the merge. The default reviewers are `sceptic` and `second`. Assign them independently.

| `python3 -m factory COMMAND --run DIR` | Options |
| --- | --- |
| `new` | `--task SLUG [--reviewers a,b]` |
| `gate` | `--result red\|green --sha SHA` |
| `build` | `--sha SHA` |
| `review` | `--reviewer NAME --verdict pass\|fail --sha SHA [--reason TEXT]` |
| `merge` | `--sha SHA` |
| `status` | Show the current phase, round, SHA and passing reviewers. |

## Measured on one private project

The sample covers merged pull requests (PRs) with a recorded review verdict from one private client project. An adversarial AI reviewer checked the changes, and a second AI reviewer also participated earlier in the period. A person merged the PRs. The extraction script is outside this repo because it reads the private repository.

The CSV uses sequential IDs in opening order. It keeps the ISO week of opening, elapsed hours rounded to one decimal place, verdict counts, review and check flags, and line counts. Exact timestamps were removed to prevent matching rows by timestamp to the private source or exposing when people worked. The file omits PR titles, descriptions, comments, links and names.

### Results

| Measure | Value |
| --- | ---: |
| Runs with a recorded verdict | 112 |
| Clean first pass | 66 of 112 (59%) |
| Mean / maximum recorded verdicts per PR | 1.64 / 9 |
| Median time from opening to merge | 0.9 hours |
| PR description mentions a red (failing) check | 82 |
| Median lines changed | 212 |

| Recorded verdicts per PR | Runs |
| --- | ---: |
| 1 | 71 |
| 2 | 24 |
| 3 | 12 |
| 4+ | 5 |

Each run is one PR. A clean first pass means the first recorded AI reviewer verdict found no problems. The sample tracks review outcomes and contains no production defect data. The red-gate flag is `yes` when the PR description contains the word `RED` (the author's convention for a failing check before the fix); this is a text match, not a verified test run. Otherwise the flag is `unknown`. Rounds and first pass come from the sceptic reviewer's verdicts; for PRs without them (earlier in the period), from the second AI reviewer's verdicts. Lines changed adds insertions and deletions.

Run `make check-data` to verify the frozen CSV checksum. `make metrics` verifies the checksum and recomputes the tables solely from the frozen CSV. It writes the summary to [results/metrics.json](results/metrics.json). The private source is unavailable to readers, who have no way to trace individual rows back to it through this repository.

![Metrics output showing the sample size, first-pass rate, review counts, time to merge, line counts and PR descriptions that mention a red check](docs/img/metrics.png)
*`make metrics` recomputes the figures from the frozen review records.*

To regenerate both screenshots locally with an installed Chrome, run `python3 scripts/screenshots.py`.

## Who is this for

Teams that let AI agents change code or business rules can use this workflow to keep a record of what was checked and approved. A support or CRM team could use it when changing an automation rule, and an analyst could use it when changing a validation rule. It has not been tested in a regulated environment.

The event log ties the gate and both reviewers’ verdicts to one version. It depends on trusted operators and provides no signatures, verified identities or tamper detection. See the [small-team rollout guide](docs/rollout.md).

## Working with agents

- [write-brief](.agents/skills/write-brief/SKILL.md) helps prepare an acceptance brief and a red gate before coding. See the [worked brief](docs/examples/write-brief-example.md).
- [second-review](.agents/skills/second-review/SKILL.md) helps a second reviewer run the gate and exercise a user-facing case independently.
- [sceptic-reviewer](.claude/agents/sceptic-reviewer.md) is a read-only Claude Code reviewer that challenges the evidence against the brief. See the [worked review](docs/examples/sceptic-review-example.md).

## Limits

- The demo replays recorded, synthetic agent messages and makes no live model calls.
- Anyone who can edit `events.jsonl` can forge an approval. Keep the run directory restricted to trusted operators.
- Build, gate and merge records use the command name as the actor. The CLI trusts the supplied evidence and records a merge decision. A human performs the Git merge.
- A reviewer can change their verdict on the same SHA. Their latest verdict counts. Each new build opens a fresh review round.
- If `events.jsonl` is corrupted, preserve a copy of the run and restore a verified snapshot of the run directory from backup or version control. Check it with `python3 -m factory status --run DIR` and recheck any evidence after the snapshot. If you have no verified snapshot, start a new run and collect fresh evidence. The CLI refuses an unreadable history and never repairs it silently.
- The measurement covers one person's process on selected PRs from one project. It has no control group, so it cannot establish that the process improves quality.
- In the measured data, “rounds” counts recorded verdicts. If a fix is merged without a recorded re-review, only the verdicts present in the record count.
- The records contain no cost per PR, so cost is unmeasured.
