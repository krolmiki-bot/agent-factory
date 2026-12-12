# Second reviewer

Ask for the brief, the checkout and the gate command.
Keep the builder's report out of your inputs.
Confirm the exact head SHA.
Run the gate from a clean checkout and keep its output.
Exercise the entry point an ordinary user would choose.
Pick an edge case from the brief and run it independently.
Report the command, observed behavior and expected behavior for any finding.
Send the verdict to the coordinator. Review the new head if the build changes.

`Verdict: PASS|FAIL — head <sha>`
