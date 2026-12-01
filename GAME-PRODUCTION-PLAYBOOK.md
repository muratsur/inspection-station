# Unreal Game Production Playbook

**Projects:** Inspection Station, Substrate, and the Road Rage asset-export pipeline  
**Engine:** Unreal Engine 5.8  
**Development model:** Blueprint-first, packaged-build gates, evidence before expansion  
**Last reviewed:** 2026-08-01

This is the execution manual for deciding what to do next. It does not replace each game's design documents.

- For Inspection Station, `PRODUCTION-ROADMAP.md` controls scope, architecture, milestones, and release readiness.
- `DESIGN.md` defines the Inspection Station product and fantasy.
- `BUILD-PLAN.md` is historical M0 implementation context, not the current production order.
- For Substrate, its own `DESIGN.md` controls the game and `TEST_ME.md` controls the current ending test.
- RoadRageAssetSource is an asset preparation tool. It is not a third game.

There is no public Markdown file that can guarantee a perfect game. The reliable parts of public repositories are narrower: naming and organization rules, build practices, test design, and examples of maintainable Unreal architecture. This playbook combines those proven practices with the actual state and constraints of these projects.

---

## 1. The rule that controls all work

**Make the smallest complete player experience, prove it in a packaged build, observe a fresh player using it, and only then add content.**

A task is complete only when all four statements are true:

- [ ] The behavior works after closing and reopening Unreal.
- [ ] The relevant Blueprint compiles with zero errors and zero warnings.
- [ ] The behavior works in a packaged Development build.
- [ ] Evidence is recorded: build name, test performed, result, and any failure.

Screenshots prove appearance. Video proves motion and interaction. Logs prove state transitions. None of the three alone proves the whole feature.

### Stop-work rules

Stop feature work immediately when any of these occurs:

- The project cannot open, save, cook, package, or launch.
- A car cycle, Substrate round, or demo ending becomes blocked.
- Two actors or systems appear to own the same state.
- A test passes only in PIE but fails in a packaged build.
- A fix requires repeatedly changing unexplained values.
- A Marketplace or GitHub asset has no verified license or source record.

Return to the smallest isolated test map, reproduce the failure, repair one owner, and rerun the same test.

---

## 2. Choose today's project

Do not split one work session across both games unless one is packaging while the other is only being documented.

1. If Road Rage has a dated delivery or production fire, work on Road Rage only.
2. If Inspection Station has an open P0/P1 recovery defect, work on Inspection Station recovery only.
3. If a fresh tester is available, run the pending Substrate ending test before starting editor work.
4. Otherwise, continue the active project's first unchecked gate in this file.

### Current order

1. **Inspection Station:** complete R0 and Gate A before city, Cesium, more cars, progression, or new anomalies.
2. **Substrate:** obtain the Sector D/C-06 ending verdict, then fix only the largest observed weakness.
3. **RoadRageAssetSource:** run only when a named downstream asset set is required.

Cesium is an optional backdrop experiment. Keep it in an isolated test map until Inspection Station Gate C passes. The product remains one garage and forecourt; Cesium must not turn it into an open-world project.

---

## 3. Every work session, step by step

### Before opening Unreal

1. Read the active milestone and its exit gate.
2. Write one sentence: `Today succeeds if ...`.
3. Select one observable behavior, not a broad category such as "polish".
4. Confirm the latest known-good project state is recoverable.
5. Check source control status. Do not delete or revert unrelated work.
6. Create a branch for risky work or a tag for a verified visual checkpoint.
7. Record the exact map and Blueprint expected to control the behavior.

### In the editor

1. Open the smallest map that reproduces the behavior.
2. Run the existing behavior once before changing anything.
3. Record the failure in concrete terms: expected, actual, reproduction steps.
4. Identify the single actor/component that should own the state.
5. Change the smallest owning graph or data row.
6. Compile immediately. Fix new warnings before continuing.
7. Test the same reproduction once in PIE.
8. Save, close the editor, reopen, and repeat once.
9. Run the milestone's repetition count, not just one successful attempt.

### Before ending the session

1. Package a Development build when player-facing behavior changed.
2. Launch the packaged executable from outside the editor.
3. Perform the exact acceptance test.
4. Save evidence under a dated test/build folder outside tracked game content.
5. Write a short result using this format:

```text
Build:
Map:
Feature:
Test:
Expected:
Actual:
Pass/Fail:
Evidence:
Next action:
```

6. Commit only a coherent, reproducible state. Never label an untested change as fixed.

---

## 4. Inspection Station: exact production path

Follow `PRODUCTION-ROADMAP.md` if any detail below conflicts with it.

### Phase IS-0: preserve and identify the baseline

- [ ] Preserve the current experiment on a safety branch/tag.
- [ ] Select the last directly verified trunk/panel checkpoint.
- [ ] Confirm which `.uproject` at the repository root is live.
- [ ] Keep the quarantined nested project disabled.
- [ ] List the authoritative gameplay map, player, vehicle, lifecycle manager, and verdict UI.
- [ ] Disable duplicate/proxy actors rather than trying to synchronize them.
- [ ] Verify one visible car actor exists from arrival through departure.
- [ ] Package and launch a Development build.

**Exit evidence:** a one-page ownership list, one packaged build, and a video showing the authoritative car actor.

### Phase IS-1: construct the car-cycle test map

The map contains only:

- Floor and garage opening.
- Player start and player collision.
- One route/spline with outside spawn, parking transform, and outside cleanup point.
- One platform or marked parking tolerance box.
- One `BP_InspectableCar` instance or one controlled spawn path.
- Minimal lifecycle manager and debug state display/logging.

Do not include city scenery, customers, narrative, economy, or decorative collision.

- [ ] Spawn the car outside the garage.
- [ ] Move the same actor along one deterministic route.
- [ ] Ease it to zero speed at an explicit parking transform.
- [ ] Log every state transition once.
- [ ] Trigger departure manually.
- [ ] Destroy only after the car reaches the outside cleanup point.
- [ ] Prevent another spawn until cleanup completes.

**Disqualifying behavior:** teleporting, actor replacement, overlap with a hidden proxy, post-parking rotation, duplicate state transition, or cleanup inside the garage.

### Phase IS-2: make SUV01 pass Gate A

Run ten consecutive cycles without restarting or repairing state between cycles.

For every cycle:

- [ ] Car enters through the visible garage opening.
- [ ] Root collision sweeps without intersecting scenery.
- [ ] Wheels rotate from distance traveled, on the correct axis and sign.
- [ ] Wheels stop at zero vehicle speed.
- [ ] Car parks inside the marked tolerance.
- [ ] Four doors and trunk begin closed.
- [ ] Camera trace identifies the actual hit component.
- [ ] Each supported panel opens and closes twice.
- [ ] The requested panel, and only that panel, moves.
- [ ] Open and closed panels block the player correctly.
- [ ] The body always blocks the player.
- [ ] No invisible volume traps the player.
- [ ] Verdict causes the same car to depart visibly.
- [ ] Cleanup happens outside.

After ten passes, close Unreal, reopen it on another day, and repeat the gate. Gate A passes only after both runs pass.

### Phase IS-3: make the vehicle contract reusable

Move car-specific values into one vehicle data row/asset:

- Body mesh and bounds.
- Root and parking offset.
- Wheel radius, spin axis, direction, and steerability.
- Supported panels and open/closed relative transforms.
- Collision profiles.
- Inspection points and evidence slots.
- Audio references and supported anomalies.

Then onboard SUV02 without branching on its class/name in the lifecycle manager.

- [ ] Alternate SUV01 and SUV02 for twenty complete cycles.
- [ ] Check actor count after every cleanup.
- [ ] Check memory/actor count returns to baseline.
- [ ] Reject any car-specific transform leaking into the other car.

This is Gate B. Do not add a third vehicle until it passes.

### Phase IS-4: reconnect the complete M0 loop

Add systems in this order:

1. One evidence slot.
2. One deterministic anomaly data row.
3. One physical clue visible without editor tools.
4. One document or manifest comparison.
5. PASS/FAIL/REPORT decision.
6. Correct/wrong feedback after commitment.
7. Departure and cleanup.
8. Next customer only after cleanup.

Test one clean case, one violation case, and one incorrect verdict for each case. Log car ID, shift seed, anomaly ID, evidence found, verdict, score effect, and cleanup.

### Phase IS-5: prove a complete shift

- [ ] Complete three fresh five-car shifts in a packaged build.
- [ ] Every case is solvable from available evidence.
- [ ] Tutorial can be completed without developer instruction.
- [ ] Quota, score, strikes, and end summary update correctly.
- [ ] Save at a shift boundary, close the game, and reload.
- [ ] No stale car, evidence, UI, or seed survives incorrectly.
- [ ] No blocker requires editor intervention.

This is Gate C. Only after it passes may work begin on a city backdrop, a third car, broader progression, or additional content production.

### Phase IS-6: vertical slice

Build only the locked scope from `PRODUCTION-ROADMAP.md`:

- Two validated car bodies.
- Five anomalies: document-only, physical-only, and combined clues represented.
- Five reliable panel positions; hood remains conditional.
- Flashlight plus one evidence-revealing tool.
- Five-customer, 25–35 minute shift.
- One consequence scene.
- Pause, settings, checkpoint, tutorial, and balanced core audio.

Then:

- [ ] Run Gates A, B, and C.
- [ ] Give the packaged build to five fresh target players.
- [ ] Do not coach them during play.
- [ ] Record completion, hesitation, wrong assumptions, blockers, and delight.
- [ ] Ask: "Did you notice something yourself and feel clever?"
- [ ] Rank the top three repeated problems by severity.
- [ ] Fix and retest those three before adding content.

### Phase IS-7: demo and release

Advance through M2–M5 in `PRODUCTION-ROADMAP.md`. At every candidate build:

- [ ] Package Shipping and Development configurations as required.
- [ ] Test on a clean Windows user account and at least one other PC.
- [ ] Verify first launch, settings persistence, save migration, restart, and quit.
- [ ] Run all car-cycle gates after any shared vehicle-system change.
- [ ] Confirm every store screenshot is reproducible in the public build.
- [ ] Keep P0/P1 at zero before external distribution.

---

## 5. Substrate: exact production path

The core loop has already passed its design gate. Do not restart pre-production or add a conventional monster/AI system.

### Phase SU-0: decide the current ending

Use the packaged build and instructions in Substrate's `TEST_ME.md`.

1. Give the build to a fresh player who has not built Sector D.
2. Ask only the stated question: whether reaching C-06 is a payoff or anticlimax.
3. Do not explain the intended meaning before play.
4. Record the full round-8 walk and the player's first response.
5. Classify the result:
   - **Keep:** C-06 lands without explanation.
   - **Revise:** intent is understood but pacing, walk length, audio, or staging weakens it.
   - **Replace:** the player does not understand why C-06 matters.
6. Change only the highest-leverage cause.
7. Retest with a different fresh player.

Do not add content while this decision is unresolved.

### Phase SU-1: lock the demo route and baseline

- [ ] Rounds 1–2 teach the route and checklist.
- [ ] The first small anomaly lands in round 2.
- [ ] Each fixture and anomaly site is legible at supported settings.
- [ ] Auto-exposure remains locked where required by the art direction.
- [ ] Every growth node advances at most once per round.
- [ ] Growth advances only while unobserved for the configured duration.
- [ ] Shift close validates every required checklist item.
- [ ] Failure increases exposure instead of showing a death/reset screen.
- [ ] Seeds/state allow every anomaly failure to be reproduced.

### Phase SU-2: validate anomalies fairly

For each anomaly data asset, run three tests:

1. **Baseline test:** complete the route with no anomaly and confirm the normal state is memorable.
2. **Detection test:** enable the anomaly and confirm a player can perceive it without inaccessible settings or color-only information.
3. **Persistence test:** save/reload or advance rounds and confirm the intended state remains deterministic.

Each anomaly ships only when:

- [ ] Earliest round and severity are valid.
- [ ] It does not conflict with another active state on the same target.
- [ ] It is noticeable but not highlighted by spoiler UI.
- [ ] The checklist response and round-close behavior are correct.
- [ ] A missed anomaly produces the intended escalation.

Prioritize shadow, checklist corruption, repetition, and audio absence over adding many biomass swaps.

### Phase SU-3: perform the audio pass

Work one sector at a time:

1. Establish a distinct room tone recognizable with eyes closed.
2. Add footsteps for every route surface.
3. Add terminal input, confirmation, and unpleasant error sounds.
4. Test expected-sound absence as an anomaly.
5. Mix dialogue/terminal beats against ambience in a packaged build.
6. Avoid jump-scare stingers.

For silent Sector D, first add only room tone and the three spoken beats. Package and replay the entire ending before adding local effects.

### Phase SU-4: performance and packaged demo gate

Capture the same route on the minimum and target PCs.

- [ ] Profile the worst Nanite/local-light/volumetric-fog corridor.
- [ ] Record frame-time evidence, not only average FPS.
- [ ] Verify no shader compilation stutter remains in the distributed route.
- [ ] Complete all eight rounds from a clean save.
- [ ] Complete the ending through C-06.
- [ ] Restart, load, settings, pause, and quit work.
- [ ] No player-visible collision gap or blocking wall remains.
- [ ] Three fresh players finish without developer intervention.

Fix repeated comprehension and navigation failures before visual additions.

---

## 6. RoadRageAssetSource: asset pipeline only

Never add gameplay to RoadRageAssetSource. Its job is to inspect licensed source packs, export a curated subset, transform it for the target engine, and produce a reproducible report.

### Asset intake

- [ ] Record pack name, vendor, store URL, purchase account, license, and allowed projects.
- [ ] Keep raw Marketplace/Fab content in the asset-source project.
- [ ] Never commit or redistribute source content when the license forbids it.
- [ ] Define a curated mesh/texture allowlist before export.

### Unreal export sequence

1. Open `Unreal/RoadRageAssetExport/RoadRageAssetExport.uproject`.
2. Run the matching `inspect_*.py` script through Unreal's Python tooling.
3. Review generated mesh dimensions, materials, and source paths.
4. Reject assets with wrong scale, missing materials, unsuitable pivots, or excessive scope.
5. Update the matching `export_*.py` allowlist.
6. Run the export script.
7. Confirm expected counts and that no unrelated asset was exported.

### Target preparation sequence

1. Run the matching `prepare_*.py` script outside Unreal.
2. Verify texture size limits and channel conversion.
3. For Unreal AORM to Unity URP conversion, verify metallic, occlusion, and smoothness channels with a known reference material.
4. Verify normal-map green-channel orientation in the target engine.
5. Open one representative opaque, emissive, metallic, and cutout material.
6. Inspect close, medium, and far distances.
7. Record asset counts and any manual exceptions.

No exported pack enters a game until legal provenance, scale, materials, collision, LOD/performance, and target-engine appearance have all been checked.

---

## 7. Unreal content and Blueprint rules

Apply these rules to new or touched production assets. Do not mass-rename a working project merely to satisfy a style guide.

### Content

- Keep project-owned assets under one top-level project folder.
- Keep maps under that project's `Maps` folder.
- Keep fundamental GameMode, controller, pawn, interfaces, and managers under `Core`.
- Keep experiments under `Developers` and never reference them from production maps.
- Use PascalCase folder names without spaces or special characters.
- Fix redirectors after moving assets, then reopen and test references.
- Use names such as `BP_`, `BPI_`, `WBP_`, `DA_`, `DT_`, `M_`, `MI_`, `SM_`, `SK_`, `T_`, `A_`, and `SFX_` consistently.

### Blueprints

- Compile with zero errors and zero warnings.
- Give each changing state one owner.
- Use enums for mutually exclusive lifecycle states instead of several overlapping booleans.
- Name functions with verbs and pure boolean queries as questions such as `CanDepart`.
- Name event handlers/dispatchers with `On`, such as `OnVerdictCommitted`.
- Break large graphs into named functions; treat roughly 50 functional nodes as a refactoring signal.
- Keep execution flow readable, handle meaningful cast failures, and delete dead nodes.
- Give editable values tooltips, categories, and safe slider/value ranges.
- Prefer Blueprint interfaces, actor components, data assets, and data tables over repeated casts and level-specific branches.

### Maps and assets

- Run Map Check and resolve player-relevant errors/warnings before a candidate build.
- Verify mesh scale, pivots, collision, UVs, material slots, and LOD/Nanite policy.
- Check texture groups and maximum sizes intentionally.
- Test visual clues at every supported quality preset.

---

## 8. Test ladder

Use the cheapest level capable of disproving the change.

1. **Compile check:** touched Blueprint has zero warnings/errors.
2. **Focused PIE check:** reproduce the changed behavior once.
3. **Reopen check:** close/reopen Unreal and reproduce it again.
4. **Repetition check:** run the milestone count without manual reset.
5. **Packaged Development check:** run outside the editor.
6. **Regression check:** run the complete car cycle, round, or ending affected by the change.
7. **Fresh-player check:** observe without coaching.
8. **Release-candidate check:** clean PC/account, Shipping build, settings/save/restart/performance.

Use Arrange-Act-Assert when writing any repeatable test:

```text
Arrange: load a known map/seed and establish the starting state.
Act: perform exactly one interaction or lifecycle transition.
Assert: inspect one observable result and record failure evidence.
```

Keep tests small, fast, and meaningfully named. The old Daedalic test plugin demonstrates this pattern well, but do not install it in these UE 5.8 Blueprint-only projects without a separate compatibility investigation; its documented setup requires C++ and older Unreal versions.

---

## 9. Bug and change protocol

### Severity

- **P0:** project/build cannot open, package, launch, or preserve data.
- **P1:** core cycle/round blocks, actor disappears/replaces, player becomes trapped.
- **P2:** wrong panel/anomaly responds, clue is impossible, collision or wheel behavior fails.
- **P3:** non-blocking presentation, alignment, copy, audio mix, or balance issue.

P0/P1 blocks feature work. P2 blocks the affected milestone. P3 is scheduled against player impact.

### Bug report

```text
Title: [System] observable failure
Build and map:
Starting state/seed:
Steps to reproduce:
Expected:
Actual:
Frequency:
Severity:
Evidence:
Suspected owner (optional):
Acceptance test:
```

### Fix discipline

1. Reproduce before editing.
2. Reduce to the smallest map/state.
3. Identify the owner, not the visible symptom.
4. Make one reversible change.
5. Rerun the exact failed test.
6. Run the adjacent regression gate.
7. Record evidence before declaring it fixed.

---

## 10. Build promotion gates

Use these names consistently:

- **Local:** editor work; may be incomplete.
- **Verified:** focused test passes after reopen.
- **Candidate:** packaged Development build passes its milestone gate.
- **Playtest:** candidate build plus written test instructions and feedback target.
- **Release Candidate:** content locked; full regression, clean-machine, save, settings, performance, and store checks pass.
- **Release:** exact approved binary archived with version and test evidence.

Never send a Local build to an external tester. Never modify a Release Candidate without creating a new build number and rerunning affected gates.

---

## 11. Public sources and how to use them

| Source | Proven value | Use here | Important limit |
|---|---|---|---|
| [Allar/ue5-style-guide](https://github.com/Allar/ue5-style-guide) | Widely adopted Unreal naming, folders, Blueprint readability, mesh/map checks; MIT licensed | New/touched content conventions and review checklist | Main text still identifies itself as UE4 and points to a v2 branch; do not force risky mass renames |
| [ikrima/gamedevguide](https://github.com/ikrima/gamedevguide) | Maintained Unreal notes covering environment, source control, build, packaging, tooling, rendering, and profiling; MIT licensed | Reference when diagnosing build, packaging, source-control, or performance work | A reference library, not a linear game-production recipe |
| [DaedalicEntertainment/ue4-test-automation](https://github.com/DaedalicEntertainment/ue4-test-automation) | Production-derived Arrange-Act-Assert, small tests, lifecycle hooks, input simulation, reports; MIT licensed | Test design vocabulary and optional future automation research | Old plugin, C++ build required, documented support predates UE 5.8 |
| [tomlooman/ActionRoguelike](https://github.com/tomlooman/ActionRoguelike) | Modern Unreal sample demonstrating modular, event-driven gameplay architecture | Architecture study if a future system genuinely requires C++ | C++ action game, not a Blueprint template and not these genres |
| [tomlooman/EpicSurvivalGame](https://github.com/tomlooman/EpicSurvivalGame) | Complete open sample and historical tutorial; MIT licensed | Historical comparison only | Author explicitly calls its standards old and recommends Action Roguelike |
| [benui-dev/UE-Specifier-Docs](https://github.com/benui-dev/UE-Specifier-Docs) | Maintained reference for Unreal C++ reflection specifiers; Apache-2.0 licensed | Consult only if profiling later justifies a C++/Blueprint API | Not relevant to ordinary Blueprint-only implementation |
| [EpicGames/UnrealEngine](https://github.com/EpicGames/UnrealEngine) | Authoritative engine source for licensed Unreal developers | Confirm engine behavior when docs and observed UE 5.8 behavior disagree | Access requires an Epic-linked GitHub account; source is not a production plan |

### Source policy

1. Prefer Epic's UE 5.8 documentation and observed engine behavior for API facts.
2. Prefer maintained repositories with an explicit license.
3. Treat stars as discovery signals, not proof of compatibility.
4. Read the repository's engine version, latest activity, issues, and license before adoption.
5. Extract a practice; do not copy an old project architecture wholesale.
6. Test every adopted practice in an isolated map and packaged build.

---

## 12. Definition of done

### Inspection Station's next meaningful success

A fresh player watches one believable car enter, inspects it without fighting controls or collision, notices fair evidence, commits to a verdict, watches the same car leave, and wants the next customer. This survives repeated packaged-build testing.

### Substrate's next meaningful success

A fresh player completes the eight-round demo, understands why C-06 matters, feels the ending land without explanation, and encounters no navigation, legibility, save, or performance blocker.

### Asset pipeline success

A licensed source pack becomes a small, documented, reproducible target-engine asset set with verified scale, materials, channels, cutouts, performance, and provenance. No manual mystery step is required to reproduce it.

Anything short of these outcomes is work in progress, regardless of how polished the editor view appears.