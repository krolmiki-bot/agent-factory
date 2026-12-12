---
name: write-brief
description: Turn an agreed task into an acceptance brief and a gate that fails on the starting commit before coding begins.
---

# Write a brief and prove the gate is red

1. Read the task and scope with the human owner. Confirm the outcome, allowed changes, time limit and who will accept the result.
2. Copy [the brief template](../../../templates/brief.md). Give each criterion an observable outcome, a command to exercise it and the expected result. Include a regression case and the conditions for stopping.
3. Copy [the gate template](../../../templates/gate.sh). Replace its sample checks with the acceptance commands. Use synthetic inputs and keep generated evidence out of tracked files.
4. Save the starting commit with `git rev-parse HEAD`. Run the gate before implementation and keep its output and exit status. Check that the intended behavior fails and that missing tools or broken setup are not the reason.
5. Give the owner the brief, gate and red output. The coordinator records the red result in the run and gives the accepted brief and same gate to the builder and both reviewers.

See the [CSV import example](../../../docs/examples/write-brief-example.md).
