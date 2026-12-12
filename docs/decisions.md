# Design decisions

## Run the same gate before and after the build

A failing result on the starting version gives the team evidence that the checked behavior was missing. A passing result on the proposed version gives reviewers a repeatable check. The operator owns the test design and must establish why the first run failed.

## Bind gate results and reviews to the build SHA

A new build may change behavior the reviewers relied on. Clearing their approvals gives each reviewer a chance to check the replacement commit. The resulting repeat work is visible in the history.

## Keep the record local

A plain append-only event file makes it easy to inspect the workflow offline. Filesystem access lets a trusted operator restore a backup, and the same access can be used to alter approvals. Signed evidence and enforced merge policies would require additional infrastructure.
