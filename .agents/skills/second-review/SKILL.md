---
name: second-review
description: Independently run the gate and exercise a user-facing acceptance case on a proposed commit.
---

# Run a second review

1. Ask for the accepted brief, gate and proposed build SHA. Keep the builder's report and the other reviewer's conclusions out of your inputs.
2. Confirm `git rev-parse HEAD` matches the supplied SHA in the review checkout. Run the same gate as the builder and capture its output.
3. Follow the [second reviewer checklist](../../../templates/second-reviewer.md). Exercise the normal entry point with synthetic data and pick a boundary case directly from the brief.
4. Give the coordinator the command, expected result and observed result for each finding. Report `Verdict: PASS|FAIL — head <sha>` on its own line. If you cannot complete the required checks, record that reason and withhold a pass.
5. Keep the checkout read-only except for temporary test output. Request a fresh review when the SHA changes.
