#!/bin/sh
# Replace the sample checks with commands from the brief.
# The gate must be red before the build. Keep the same checks for the green run.
set -u
failed=0

check() {
    number=$1
    description=$2
    shift 2
    if "$@"; then
        printf '%s OK %s\n' "$number" "$description"
    else
        printf '%s MISSING %s\n' "$number" "$description"
        failed=1
    fi
}

check 01 'expected artifact exists' test -f path/to/expected-artifact
check 02 'project checks pass' sh path/to/project-checks.sh

if [ "$failed" -eq 0 ]; then
    echo GREEN
else
    echo RED
fi
exit "$failed"
