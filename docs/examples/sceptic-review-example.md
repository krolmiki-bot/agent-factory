# Worked example: catch a gap in the CSV import checks

An AI agent wrote this synthetic walkthrough using the [sceptic reviewer instructions](../../.claude/agents/sceptic-reviewer.md). The abbreviated build ID `sha1` comes from the demo. This is a walkthrough of its recorded review, and its values are illustrative.

**Input** — The brief requires the import to reject blank IDs and report the row number. The builder's gate has passed on the first build.

**Check** — Read the gate to see which blank values it tests. A check for an empty field can pass even if the import uses `if not row["id"]` and accepts spaces. Exercise the normal importer with a header and a single spaces-only field:

```csv
id
"   "
```

**Expected** — Reject the import and report line 2. **Recorded observation** — The first build accepted the row. The error blocks the brief's ID criterion. Run `make demo` to see the recorded refusal to merge that build.

The [worked brief](write-brief-example.md) includes the missing check. With that check in the gate from the start, the first build would fail before reaching review. The demo shows the failure mode when a gate leaves that case out.

Verdict: FAIL — head sha1
