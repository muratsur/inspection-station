#!/usr/bin/env bash
# Run a Python script in UnrealEditor-Cmd and turn the run into a real exit status.
#
# The editor could die during shutdown in Cesium's Gaussian Splat subsystem, after the script had
# already written its markers, so the editor's own status told us nothing. The plugin is therefore
# disabled for these runs (-DisablePlugins=CesiumForUnreal): with it disabled the Cesium module is
# never loaded, and 4/4 such runs exited 0. Override with UE_DISABLED_PLUGINS= (empty) if a run
# really needs Cesium.
#
# Prints one UE_RUN line and exits: 0 pass, 1 fail marker, 2 no marker at all, 3 editor died with no
# marker, 4 pass marker plus fail marker (contradictory run).
#
# usage: Scripts/ue_run.sh <script.py|absolute path> <pass-regex> [fail-regex]
set -uo pipefail

script=${1:?usage: ue_run.sh <script.py> <pass-regex> [fail-regex]}
pass=${2:?usage: ue_run.sh <script.py> <pass-regex> [fail-regex]}
fail=${3:-_ABORT|_FAIL|DEFERRED_TO_LOG}

root=$(cd "$(dirname "$0")/.." && pwd)
case "$script" in
    /*) script_path=$script ;;
    *)  script_path=$root/$script ;;
esac
name=$(basename "$script_path" .py)
# UE_LOG_SUFFIX (e.g. _part2) keeps a second run of the same script from overwriting the first log.
log="$root/Saved/Logs/run_${name}${UE_LOG_SUFFIX:-}.log"
editor="/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"

plugin_args=()
plugins=${UE_DISABLED_PLUGINS-CesiumForUnreal}
[ -n "$plugins" ] && plugin_args=("-DisablePlugins=$plugins")

rm -f "$log"
"$editor" "$(cygpath -m "$root/InspectionStation.uproject")" \
    -ExecutePythonScript="$(cygpath -m "$script_path")" \
    ${plugin_args[@]+"${plugin_args[@]}"} \
    -windowed -unattended -nosound -abslog="$(cygpath -m "$log")" > /dev/null 2>&1
editor_exit=$?

if grep -qE "$pass" "$log" 2>/dev/null; then
    if grep -qE "$fail" "$log" 2>/dev/null; then
        verdict=pass_with_fail_markers; status=4
    else
        verdict=pass; status=0
    fi
elif grep -qE "$fail" "$log" 2>/dev/null; then
    verdict=fail; status=1
elif [ "$editor_exit" -ge 128 ]; then
    verdict=editor_died_no_marker; status=3
else
    verdict=no_marker; status=2
fi

echo "UE_RUN script=$name verdict=$verdict editor_exit=$editor_exit status=$status log=$log"
exit "$status"
