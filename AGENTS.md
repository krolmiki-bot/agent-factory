# Working on Agent Factory

- Run `make test` to check the workflow.
- Run `make demo` to replay the recorded task.
- Run `make quickstart` to replay the demo and print the status command to run next.
- Run `make clean` to remove generated output.
- Use `python3 -m factory --help` for the CLI.

Use only the Python standard library. Work offline and use synthetic examples.
Never weaken a refusal to make a test pass. Keep events append-only.
Keep credentials, personal information and local paths out of tracked files.

## Lessons

- [2026-12-13, screenshots] Chrome needs a local profile socket and cannot nest its sandbox in the macOS restriction → block IP traffic and render only the generated local HTML inside that restriction → rerun `python3 scripts/screenshots.py` and inspect both PNGs.
