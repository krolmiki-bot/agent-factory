# Repository agent rules

Read the accepted brief and its boundaries before working.
Record the task and required reviewers in a run directory.
Run the gate before implementation and keep the red result.
Make only the changes needed by the brief.
Record the build SHA and run the same gate again.
Give each reviewer the brief and the exact build SHA.
Keep the builder's report away from the second reviewer.
Record each reviewer verdict on that SHA.
After a new build, rerun the gate and request fresh reviews.
Record merge only when every required reviewer passed the current SHA.
Keep private inputs and credentials out of evidence and commits.
