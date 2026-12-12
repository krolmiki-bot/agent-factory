# Worked example: brief and red gate for CSV import

An AI agent wrote this synthetic example following the [write-brief skill](../../.agents/skills/write-brief/SKILL.md). The repo's demo uses the same scenario. This example specifies checks for a hypothetical import project.

## Brief

**Goal** — A CSV import stops at the first blank ID and tells the operator which row to fix.

**Acceptance** — A file with a valid ID imports successfully. A CSV data row whose ID is empty or contains only spaces is rejected, with the physical line number including the header. Check this through the import entry point.

**Execution limits** — Change only import validation and its tests. Use synthetic CSV input and work offline. Report the exact proposed commit, observed gate output and any unmet criterion.

## Gate prepared before implementation

Start from [the gate template](../../templates/gate.sh). Replace the sample checks with these calls, assuming each named test exercises the import entry point on an isolated fixture:

```sh
check 01 'valid ID imports' python3 -m unittest tests.test_import.ImportTests.test_valid_id
check 02 'empty ID rejected with row number' python3 -m unittest tests.test_import.ImportTests.test_empty_id
check 03 'spaces-only ID rejected with row number' python3 -m unittest tests.test_import.ImportTests.test_spaces_only_id
```

On the starting commit, expect the valid ID check to pass and the rejection checks to fail because the import accepts those rows. Verify that every test ran. Save the actual output, exit code and starting SHA in the run evidence, then give the builder the same gate.
