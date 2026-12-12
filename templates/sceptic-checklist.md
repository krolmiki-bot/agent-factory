# Sceptic review

Read the brief and confirm the exact head SHA under review.
Re-run the unchanged gate and record its output.
Check each acceptance criterion and cite the output, file or observation supporting it.
Inspect what each test asserts. Look for tests that pass with the feature removed.
Try one plausible boundary case and report the input and result.
Read the diff for changes outside the brief and for unintended behavior.
Look for committed credentials, personal information and local paths.
Describe each blocking failure with steps to reproduce it.
Record your final verdict on the exact head:

`Verdict: PASS|FAIL — head <sha>`
