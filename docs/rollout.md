# Roll out Agent Factory in a small team

Pick a local, low-risk coding task whose outcome can be checked with synthetic inputs. Give responsibility for the brief, acceptance and merge to a human owner.

## Week one

1. Run `make quickstart` together. Inspect the event log after the demo and explain why the passing review of a previous commit could not clear the new build.
2. The owner writes acceptance criteria and uses the gate template to turn them into commands. Run the gate on the starting commit and record which expected behavior fails.
3. Assign a builder, a sceptic and a second reviewer. Give the reviewers the brief and exact commit independently. Keep the builder's conclusions and the reviewers' conclusions out of each other's inputs.
4. After the build the owner records the gate and both reviews on the commit they checked. When a fix changes the SHA, rerun the gate and request fresh reviews.
5. The owner verifies the merge target and checks the workflow with the CLI. Keep the Git merge under the owner's control and reconcile the workflow record with the actual merge.

## Week two

1. Use the same approach on a few comparable tasks. Include a task that needs rework so the team practices discarding approvals from an older build.
2. Keep the review notes and acceptance output where reviewers can read them. Record opening and merge times, the first verdict, each recorded verdict and whether a pre-build failure was shown.
3. Compare the clean first-pass rate, mean and maximum recorded verdicts per PR, and median time from opening to merge. See [Measured on one private project](../README.md#measured-on-one-private-project) for the definitions. Run `make metrics` to reproduce the figures for the bundled sample. Track the pilot separately, with the same definitions.
4. Discuss cases where a quick merge missed a defect or reviews repeated the same check. Refine the brief or review instructions before expanding the pilot.

## When to skip it

Skip the full workflow for a disposable experiment whose changes will be discarded. Pause the pilot if the team cannot arrange independent reviews or cannot write acceptance checks that capture the user outcome.

For workflows that require signed approvals, reliable reviewer identity or enforced branch policies, use the team's managed approval and audit system. This project's local record depends on trusted operators.
