# Driver interviews

Park beside a customer and press **T** to open the interview. The driver has one of four backgrounds and a reason for travelling. Press **6** for purpose, **7** for the cargo declaration, **8** for vehicle history, and **9** to follow up on evidence. **T** closes the conversation; **Tab** switches to the evidence clipboard.

Initial claims depend on the driver's background, not hidden guilt. Clean and anomalous cars can produce the same statement. Asking about the vehicle records claims about the identity plate, paint and wheels. The declaration records what the driver says about the load. Original statements remain visible after a follow-up so the player can compare accounts.

VIN and paint follow-ups require the corresponding clipboard check and the vehicle-history question. Cargo/wheel follow-ups require the appropriate prior question, an examined panel and an attached photo. A contradicted driver changes their account; a clean case maintains the original account. Statements provide leads and do not bypass photo requirements, alter the daily directive, or automatically prove a seizure.

The verdict card includes the driver's departure response. Blocked submissions do not trigger a response. Interviews are restricted to parked vehicles within 450 cm, outside the career desk, before game over. Moving away, vehicle departure and the next customer's reset close or clear the interview state.

Implementation is Blueprint runtime logic in `BP_InspectableCar` and `WBP_HUD`; Python is only editor construction/testing tooling. `Scripts/BuildDriverInterviews.py` constructs the feature in the owning editor. Pre-feature assets are backed up in `Saved/Interviews/Backup`. No new runtime plugin or external service is required.

## Validation

`Scripts/TestDriverInterviews.py` runs in a separate editor process with a unique automation save slot. It checks all four contradiction types, unchanged opening claims across hidden case types, availability guards, keyboard interactions, verdict integration and customer reset. Test fixture changes are not saved into assets.

`Saved/Logs/TestDriverInterviewsFinal.log` reports `DRIVER_INTERVIEWS_SUITE_PASS`. The final transcript and reaction screenshots (`Saved/Interviews/Review/interview00001.png` and `reaction00001.png`) were visually checked: line breaks render correctly and all content fits. Accepted verdicts clear any earlier blocked-submission notice.

`Saved/Logs/TestEvidenceInterviews.log` reports `EVIDENCE_SUITE_PASS`, including all ten verdict-rule cases and the photo/keyboard/reset checks. Neither final test log contains Blueprint runtime errors or Accessed None errors.

The Windows package completed successfully (DriverInterviewsPackage.log, ExitCode=0). After relocation to E:/Projects/InspectionStation, standalone verification passed at 1280x720 using a fresh isolated profile under C:/Users/Murat/Projects/InspectionStation/Saved/StartupProbe. Verified T opens the interview; 6, 7 and 8 record purpose, declaration and vehicle history with correct wrapping and line breaks; 9 blocks follow-up without evidence; Tab replaces the interview with the clipboard without overlap. StartupProbe.log contains no Blueprint runtime errors, Accessed None errors, script errors or fatal errors. The earlier launch stall did not recur with this fresh profile; its specific cause was not established. Interview build/test scripts resolve paths relative to their own project directory. The test game was closed and the user editor was left open.
