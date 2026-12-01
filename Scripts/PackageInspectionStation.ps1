param(
    [string]$EngineRoot = 'C:/Program Files/Epic Games/UE_5.8'
)
$projectRoot = Split-Path -Parent $PSScriptRoot
$projectFile = Join-Path $projectRoot 'InspectionStation.uproject'
$automationTool = Join-Path $EngineRoot 'Engine/Build/BatchFiles/RunUAT.bat'
$editorCommandlet = Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
# The Blueprint project has a generated runtime target, but no project editor target.
# Cook with the installed editor directly; UAT otherwise requires a nonexistent editor receipt.
& $editorCommandlet $projectFile -run=Cook -TargetPlatform=Windows -Map=/Game/InspectionStation/Maps/Lvl_Garage -iterate '-ini:EditorPerProjectUserSettings:[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]:bAutoStartServer=False' -unattended -utf8output -stdout -FullStdOutLogOutput
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $automationTool BuildCookRun "-project=$projectFile" -nop4 -platform=Win64 -clientconfig=Development -build -skipbuildeditor -skipcook -stage -pak -map=/Game/InspectionStation/Maps/Lvl_Garage -unattended -utf8output
exit $LASTEXITCODE
