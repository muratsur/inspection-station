# Career progression

The between-shift screen now includes a career desk, a report for the previous completed shift, and two equipment purchases.

- **Document scanner (150):** open the clipboard with Tab and press G near the parked car to record VIN and paint together. Compare the recorded values with the manifest; it does not make the decision for you.
- **Inspection lamp (100):** a portable local light follows the inspector and helps illuminate nearby surfaces. It is enabled automatically while owned.
- Purchases reject insufficient funds and duplicate ownership, and are restricted to the between-shift career desk.

The shift report records inspected cars, correct decisions, rewards, penalties, the existing 200 running cost, and the closing balance before equipment purchases. The existing shift quotas and +50/-100 verdict payments remain in place.

Career progress is stored with Unreal SaveGame in slot `InspectionCareer_v1`. It saves after accepted verdicts and equipment purchases, and loads before the first customer is generated. Saved data includes money, day, score, strikes, shift counts, standing order, owned equipment, and the last shift report. Photos and scene objects are not serialized. On reopening, the next unprocessed customer is generated. A failed career can retry from its last saved non-game-over checkpoint.

Save and load feedback appears on the career desk. An unreadable or incompatible save starts from the default career state with a visible notice. The editor and packaged game may use different SaveGames directories.

## Verification

`Scripts/TestCareerProgression.py` uses a uniquely named automation save slot, never the player's slot. It checks fresh funds, purchases, duplicate/insufficient-funds/active-shift guards, load restoration, report accounting, lamp creation without duplication, and scanner keyboard input.

`Scripts/TestCareerRestart.py` verifies the saved automation career through BeginPlay in a separate editor process. `Scripts/TestEvidenceVerdicts.py` now also uses its own automation save slot.

Verified in separate editor playtests:
- `Saved/Logs/TestCareer.log`: `CAREER_SUITE_PASS` (including scanner keyboard input).
- `Saved/Logs/TestCareerRestart.log`: `CAREER_PROCESS_RESTART_PASS` restored money 250, day 2, both tools, and the previous shift report through BeginPlay.
- `Saved/Logs/TestEvidenceCareer.log`: `EVIDENCE_SUITE_PASS`.
- The report layout was visually checked; long directives wrap inside the panel.

Standalone verification on November 6, 2026:
- Scanner purchase changed funds from 400 to 250; a second click reported "Already owned - no charge" and retained 250.
- Lamp purchase changed funds from 250 to 150 and showed both tools owned.
- Tab then G near the parked car populated observed VIN and paint. The test car's black paint remained distinct from the amber manifest.
- Test saves were confirmed under `Saved/Career/StandaloneProfile/Saved/SaveGames`, isolated from the player's normal profile.
- Removed the header's duplicate balance, which could become stale after purchases. Available funds remains live below the equipment buttons.

- `Saved/Logs/CareerPackagePolished.log`: final build and staging succeeded, AutomationTool exit code 0.
- Restarted that final packaged build with the same isolated profile: the desk displayed "Career restored", available funds 150, scanner owned, and lamp owned. The corrected header displayed payment/running-cost rules without a duplicate balance. All text fit at 1280 x 720.

Packaged executable: `Saved/StagedBuilds/Windows/InspectionStation.exe`.
