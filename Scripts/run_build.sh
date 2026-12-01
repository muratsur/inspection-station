#!/usr/bin/env bash
# Rebuild the car underbody and run its gate. Exit status: 0 only when the gate passed.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
exec "$here/ue_run.sh" "$here/BuildCarUnderbody.py" 'UB_VERIFY_PASS' \
    'AssertionError|UB_VERIFY_FAIL|LogBlueprint: Error'
