# Evidence verdicts

In a parked customer's inspection, press Tab to open the clipboard. Q cycles the reason: contraband, VIN mismatch, stolen wheel, paint mismatch, standing order. C captures a photo; 3/4/5 selects a captured photo; V attaches that photo to the selected reason. R submits the seizure. F submits a release without requiring an accusation or photo.

Changing the reason clears its attachment. Reviewing another photo does not replace an attached photo until V is pressed. The next customer's ResetCar clears the reason, photo reference, photo index, and feedback. Attachments record the player's chosen evidence; the game does not analyze image contents.

The authoritative BP_InspectableCar.Report gate requires a parked car and a reason/photo attachment for seizures. Missing evidence does not consume the customer, change money, or add a strike. Accepted submissions use the existing daily directive and standing-order rules. A seizure also requires a matching reason. Correct decisions retain the existing +50 reward; incorrect decisions retain the existing -100 penalty and strike. Repeated submission after departure begins has no effect.

The result card shows the outcome, payment, balance, reason, and photo number for five seconds.

## Verification

`Scripts/TestEvidenceVerdicts.py` runs in a separate Unreal editor instance, changes fixture variables only in that unsaved instance, and exits. It covers keyboard input, missing evidence, attachment, reason changes, duplicate submissions, all five reasons, incorrect seizures, releases, daily directive exceptions, money/strike outcomes, and customer reset.

Latest editor test: `Saved/Logs/TestEvidenceVerified.log` reports `EVIDENCE_SUITE_PASS`. Screenshots: `Saved/EvidenceReview/attached00002.png` and `verdict00002.png`. All three changed Blueprints compiled with warnings treated as errors.

## Packaging configuration

Use `Scripts/PackageInspectionStation.ps1` for the Development garage build. It disables only the cook process's automatic MCP server, avoiding a port collision with an open editor.

The project pins Cesium plugin descriptor version 93 (Cesium 2.28), matching the project-local plugin used by the editor. The engine also has Cesium 2.29 installed; leaving the version unspecified caused runtime builds to mix the engine descriptor with project-local module rules. The local descriptor explicitly sets `EnabledByDefault: false`; the project still explicitly enables it. This makes Unreal generate a runtime target rather than stage the stock executable without the plugin dependencies.

Houdini is enabled only for editor targets. The garage scan found no Houdini runtime actors/components (`Saved/Logs/CheckGarageHoudini.log`). Its installed runtime module could not be resolved by the engine's precompiled module rules. Editor tooling remains enabled.

## Standalone smoke test

The Development package completed successfully (`Saved/Logs/EvidencePackageRuntime.log`, ExitCode 0). The staged executable launched and the Begin Shift menu entered the garage.

Keyboard playtest verified photo capture (0 to 1 saved), clipboard preview, missing-evidence blocking with balance 400 and zero strikes unchanged, Q reason selection, V attachment, and R submission. The tested submission displayed the filed contraband reason and photo 1, applied the -100/one-strike verdict, and advanced to the next customer. The next customer's clipboard cleared the previous photos, reason, and attachment. Both test-created game instances were closed afterward.

Executable: `Saved/StagedBuilds/Windows/InspectionStation.exe`.
