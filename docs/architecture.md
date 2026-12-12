# Architecture

The CLI is a local recorder for an agreed development workflow. A run directory holds `run.json` with the task and required reviewers, and `events.jsonl` with the history. Use a separate run directory per task.

- `factory/cli.py` locks the run directory's lock file and uses the replayed state to decide whether to append a transition or a refusal. Commands take the SHA and gate or review result from the caller.
- `factory/state.py` reconstructs the current build, gate and passing reviewers. Recording a new build clears the previous gate and reviews. A red result on the current build also clears approvals.
- `factory/demo.py` replays synthetic agent messages, two builds and rejected transitions. `make quickstart` runs this replay and prints a command to inspect its final state.
- `factory/metrics.py` checks the frozen CSV against its checksum and computes aggregate measures offline. Its source is the CSV, independently of demonstration events.

The operator runs the gate, assigns independent reviewers and performs the Git merge. The CLI records supplied evidence and checks that every required reviewer passed the same build before it will record the merge. Access to the run directory is part of the trust boundary.
