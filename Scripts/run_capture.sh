#!/usr/bin/env bash
# Capture one underbody variant in two play sessions, each under the ~70 s shutdown-crash limit.
# usage: Scripts/run_capture.sh <1|2>
set -uo pipefail
variant=${1:?usage: run_capture.sh <1|2>}
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
printf '%s\n' "$variant" > "$root/Saved/Underbody/variant.txt"
status=0
for part in 1 2; do
    UB_CAPTURE_PART=$part UE_LOG_SUFFIX=_part$part "$here/ue_run.sh" \
        "$here/CaptureUnderbodyVariant.py" "UB_CAP_DONE $variant part=$part" \
        'UB_CAP_FAIL|UB_CAP_LAMP_FAIL' || { status=$?; break; }
done
exit "$status"
