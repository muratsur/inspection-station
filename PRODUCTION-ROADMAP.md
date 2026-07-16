# INSPECTION STATION — Production Roadmap

- **Version:** 1.0
- **Date:** 2026-07-15
- **Status:** Authoritative production plan
- **Product:** Single-player first-person vehicle-inspection game for PC/Steam
- **GitHub:** [muratsur/inspection-station](https://github.com/muratsur/inspection-station)

---

## 1. Purpose and document authority

This roadmap converts the concept into a game that can be developed, tested, marketed, and shipped without repeatedly breaking its core loop.

The documents have separate jobs:

- `DESIGN.md` defines the fantasy, audience, tone, and long-term feature ideas.
- `BUILD-PLAN.md` describes the original proof-of-concept implementation.
- **This file controls production order, scope, quality gates, and release readiness.**
- A feature is not complete because it appeared once in the editor. It is complete only when its acceptance tests pass in a packaged build.

The current project is still in **pre-production/recovery**, not full production. The existing car, doors, collisions, arrival/departure, and interaction failures must be solved as one coherent system before adding the city, more cars, progression, or Steam assets.

---

## 2. Product thesis

### One-line pitch

**Papers, Please in a vehicle inspection garage:** physically inspect each car, compare evidence with its documents, make a verdict, and live with the consequences.

### Player fantasy

The player is not a mechanic and does not drive the cars. The player is an observant inspector whose judgment matters. The pleasure comes from:

1. A car arriving and becoming a believable physical object.
2. Opening panels and using tools to search it.
3. Noticing a discrepancy the game never highlighted for them.
4. Connecting physical evidence to documents and rules.
5. Committing to a decision under pressure.
6. Seeing a mechanical, financial, or narrative consequence.

### Non-negotiable pillars

1. **Tactile inspection.** Doors, hood, trunk, wheels, documents, and tools must feel dependable and readable.
2. **Fair deduction.** Every correct judgment must be supported by discoverable evidence. Difficulty comes from attention and rule combinations, not invisible randomness.
3. **Meaningful consequences.** Passing and accusing affect quota, income, strikes, people, and story.
4. **Focused scope.** One excellent garage and forecourt are more valuable than a large empty city.
5. **Systemic content.** New cars and anomalies enter through validated data and reusable components, not one-off fixes.

---

## 3. What successful comparable games teach us

| Game | Proven strength | Lesson for INSPECTION STATION | What not to copy |
|---|---|---|---|
| [Papers, Please](https://store.steampowered.com/app/239030/Papers_Please/) | Simple physical work gains depth through layered rules, time pressure, recurring people, and consequences. | Keep the basic action understandable, then introduce one rule or moral complication at a time. Let routine make unusual details meaningful. | Do not reproduce its interface, setting, or exact rule structure. Our physical car inspection must be the identity. |
| [Contraband Police](https://store.steampowered.com/app/756800/Contraband_Police/) | Combines document comparison, physical search tools, station progression, and narrative choices. | Documents and physical evidence should confirm or contradict each other. Tools should reveal new evidence rather than add busywork. | Do not chase its open world, combat, driving, or six-year content scope. |
| [Car Mechanic Simulator 2021](https://store.steampowered.com/app/1190000/Car_Mechanic_Simulator_2021/) | Detailed, satisfying interaction with vehicles; generated orders are mixed with authored missions and progression. | Vehicle handling and sound need high tactile quality. Mix reusable anomaly combinations with authored story inspections. | Do not attempt hundreds of repair parts or a full mechanic simulation. |
| [Static Dread: The Lighthouse](https://store.steampowered.com/app/3298940/) | A focused workplace loop supports atmosphere, escalating events, and story without requiring a large world. | The garage, radio, weather, customers, and end-of-shift events can create a strong world within one location. | Do not bury inspection beneath unrelated horror events. Tone must support the job. |

### Professional-development conclusions

- Volition's GDC production talk treats a vertical slice as the gate that proves the team understands both **what the game is** and **how to build it**. It is not merely a pretty demo. See [The Vertical Slice Challenge](https://www.gdcvault.com/play/1022329/Inside-Unity-5-Engine-Architecture) and its [presentation](https://media.gdcvault.com/gdc2015/presentations/Donovan_Greg_TheVerticalSlice.pdf).
- Lucas Pope derived *Papers, Please* from an ordinary process he found interesting, then designed mechanics around that process. That reinforces our advantage: the inspection procedure itself must be fun before story or scale is added. See [Game Developer's Lucas Pope interview](https://www.gamedeveloper.com/design/road-to-the-igf-lucas-pope-s-i-papers-please-i-).
- Crazy Rocks reports that *Contraband Police* took six years, while developer comments summarized by GameDiscoverCo emphasize repeated gameplay iteration by a team that grew from three to five. Our plan must win through focus, not by matching its feature count. See [Crazy Rocks Studios](https://www.crazyrocksstudios.com/) and [GameDiscoverCo's developer-backed analysis](https://newsletter.gamediscover.co/p/contraband-police-how-it-hit-big).

**Strategic decision:** build the smallest polished version of the complete fantasy, test it with strangers, and expand only after players enjoy the job without coaching.

---

## 4. Locked scope

### Vertical slice target

A 25–35 minute representative shift containing:

- One garage and a short visible exterior arrival/departure lane.
- Two production-ready vehicle bodies with paint variants.
- Five anomaly types, including at least one document-only, one physical-only, and one combined clue.
- Five inspectable panel positions: four side doors plus trunk/liftgate; hood is added only if reliable.
- Manifest/VIN comparison.
- Two tools: flashlight and one evidence-revealing tool such as UV light or inspection mirror.
- Five customers in a fixed but replayable shift.
- Pass/accuse decision, score, strikes, quota, pay, and one consequence scene.
- Tutorial prompts, pause menu, settings, save/checkpoint, and balanced core audio.

### Public demo target

A polished 45–60 minute build containing:

- Three shifts with a clear beginning, escalation, and cliffhanger.
- Three production-ready car bodies, with visual variants that do not alter collision or panel rigs.
- Eight validated anomaly types and several combined cases.
- A small recurring cast and at least two decisions that affect later dialogue.
- End-of-shift summary, earnings/upgrades, and a reason to wishlist the full game.

### Launch target

Scope remains conditional on demo response. The initial planning envelope is:

- 6–8 vehicle bodies, each passing the same onboarding test suite.
- 20–25 anomaly types with difficulty tiers and compatible combinations.
- 10–15 authored shifts plus an endless mode.
- 4–6 hours for a first story completion.
- Three endings driven by decisions and work performance.

### Explicitly out of scope before the demo

- Open-world driving.
- Combat or police chases.
- Customer vehicles driven through Chaos physics.
- A large explorable city.
- Multiplayer.
- Full car repair simulation.
- More cars before the two-car vertical-slice gate passes.

The city asset pack may be used only as a **lightweight exterior backdrop** beyond the garage door: one road segment, distant buildings, sky, lighting, and audio. It must not become a second game.

---

## 5. Recovery milestone R0 — establish a trustworthy baseline

**Goal:** stop layering fixes on contradictory implementations.

### Work

1. Preserve the current broken experiment on its own branch/tag.
2. Restore the last visually verified trunk and panel baseline (`6c14234`, or the best verified checkpoint after direct review).
3. Disable the experimental `InspectionStationFixes` runtime plugin unless a specific feature cannot be implemented safely in Blueprint.
4. Confirm the project opens, compiles, plays, and packages without hidden editor-only state.
5. Document the actual active Blueprint and level names. Remove or quarantine duplicate vehicle managers, proxy cars, and abandoned experiments.
6. Create a one-page test map containing only the floor, player, route, platform, and one car.

### Exit gate

- The team can identify one authoritative actor for the visible car.
- Exactly one system owns car movement.
- Exactly one system owns each panel's pose.
- No hidden proxy replaces or overlaps the arriving car.
- The clean project can be reproduced after closing and reopening Unreal.
- A packaged Development build launches successfully.

**No new gameplay feature begins until R0 passes.**

---

## 6. Core technical architecture

### 6.1 One authoritative vehicle actor

Use one `BP_InspectableCar` instance from outside arrival through inspection and departure. Never drive one actor in and replace it with another parked actor.

Recommended composition:

- Root collision component sized to the body.
- Vehicle skeletal/static body mesh.
- Wheel visual components or wheel bones.
- Door/panel components with explicit hinge pivots.
- Inspection-point components.
- Evidence-slot components.
- Data asset or data-table row defining body, panels, bounds, wheel radius/axis, audio, and supported anomalies.

### 6.2 Deterministic movement, not driving simulation

The customer is not player-controlled. Use a spline or authored route and a state-driven movement curve. This is easier to stage, test, and reproduce than simulated vehicle AI.

Required states:

`QueuedOutside → Arriving → Aligning → Parked → Inspecting → DecisionLocked → Departing → Cleared`

Rules:

- State transitions occur once and are logged.
- The car is never teleported to a different parked actor.
- A new car cannot spawn until the old car reaches `Cleared` and is destroyed.
- Arrival uses a cleared route and a swept root collision; decorative garage props cannot overlap the parking envelope.
- Parking ends at an explicit transform, eases to zero speed, and never rotates after alignment.
- Departure follows the route through an open garage door before cleanup.

Wheel rotation is derived from distance traveled:

`rotation degrees = distance traveled / wheel circumference × 360`

Each car data row specifies its wheel radius, spin axis, direction sign, and steerable wheels. Wheels stop when vehicle speed reaches zero. If a full Chaos vehicle is ever required, follow Epic's complete vehicle stack rather than a hybrid implementation: [Chaos Vehicles setup](https://dev.epicgames.com/documentation/en-us/unreal-engine/how-to-set-up-vehicles-in-unreal-engine).

### 6.3 Panels and collision

Preferred implementation: separate panel mesh components with pivots authored at their real hinges. Animate their **relative transform** with one Timeline per requested panel state.

- Closed panel collider: blocks `Pawn`, `Visibility`, and inspection traces.
- Open panel collider: remains attached to and aligned with the moving panel, still blocks `Pawn`.
- Doorway/opening: does not receive an invisible blocker once the door has moved.
- Vehicle body: always blocks the player.
- Interaction trigger: overlaps only; it never supplies physical collision.

If a skeletal mesh is retained, panel bones must have correctly constrained bodies in its Physics Asset. Epic's [Physics Asset Editor](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-asset-editor-in-unreal-engine) and [Constraints guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/constraints-user-guide-in-unreal-engine) define the proper body/hinge model. Use a custom collision profile derived from Epic's [collision response reference](https://dev.epicgames.com/documentation/en-us/unreal-engine/collision-response-reference-in-unreal-engine).

Do not try to solve panel collision by sweeping a parent actor while child meshes move. Epic notes that `SetActorLocation` sweep checks only the root component: [Set Actor Location](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Transformation/SetActorLocation).

### 6.4 Interaction

Use one camera line trace and an interaction interface:

1. Trace from camera center on a dedicated `InspectTrace` channel.
2. Read the actual hit component and, where applicable, bone name.
3. Call `IInteractable::Interact` on that component/owner.
4. That component maps directly to `DoorFL`, `DoorFR`, `DoorRL`, `DoorRR`, `Trunk`, `Hood`, or evidence.

Never choose a door by proximity to the player, screen side, or a second trigger volume. The front-door/back-door mismatch is an identification bug, not an animation bug.

### 6.5 Data-driven anomaly system

Each anomaly row should contain:

- Stable ID and display name.
- Difficulty tier.
- Compatible car bodies and evidence slots.
- Required tool, if any.
- Physical clue and document clue.
- Correct verdict and score/strike effect.
- False-positive protections.
- Tutorial availability.
- Validation status.

Seed random generation per shift so every failure can be reproduced from a logged seed and VIN.

---

## 7. Quality gates for the core loop

### Gate A — one car

Run 10 consecutive full cycles with SUV01:

- Drives in visibly through the garage door.
- Follows the correct direction and never teleports, flips, hovers, shakes, or overlaps props.
- Wheels rotate on the correct axis and direction, then stop.
- Parks inside a marked tolerance box on the platform.
- All supported panels start closed.
- Each panel opens/closes twice and the correct panel responds.
- The inspector cannot walk through the body or opened/closed panels.
- The inspector is never trapped by an invisible collider.
- Verdict triggers departure; the same visible car drives fully outside.
- Cleanup happens outside, then and only then may the next car spawn.

### Gate B — two cars

Repeat alternating SUV01/SUV02 for 20 cycles:

- No car-specific transform is applied to the other body.
- No duplicate or stale actor remains.
- Parking and route tolerances pass for both.
- All panel and collision tests pass for both.
- Memory and actor counts return to baseline after cleanup.

### Gate C — complete shift

Complete three fresh five-car shifts in a packaged build:

- Tutorial, inspection, evidence, decision, quota, score, strikes, end summary, save, and reload all work.
- Every generated case is solvable.
- No blocking bug requires editor intervention.
- Logs contain state transitions, car ID, seed, panel request, evidence found, verdict, and cleanup.

Failure of any gate reopens the milestone. “Mostly fixed” is not a pass.

---

## 8. Production milestones

Durations are planning ranges, not promises. Each milestone begins only after the previous exit gate passes.

### R0 — Recovery and baseline (2–4 focused days)

Deliver the clean architecture and pass Gate A with one car.

### M0 — Core-loop proof (1–2 weeks)

- One car, one complete inspection, one anomaly, one decision, one departure.
- Correct movement, wheels, interactions, panels, and collisions.
- Basic sounds and readable UI.
- Gate A passes twice on separate days after fresh editor launches.

**Decision:** if strangers do not understand or enjoy the inspection without coaching, redesign the loop here—not after adding content.

### M1 — Vertical slice (4–6 weeks)

- Locked vertical-slice scope from Section 4.
- Reusable car onboarding and anomaly validation tools.
- First complete shift, consequence, settings, and save/checkpoint.
- Gates A, B, and C pass.
- Five external players complete a recorded session without developer instruction.
- Top three comprehension/friction problems are fixed and retested.

### M2 — Store-ready alpha (3–5 weeks)

- Stable visual identity, final title direction, capsule concept, and representative gameplay.
- Three-car content target approached only through the validated onboarding pipeline.
- Audio, lighting, UI, tutorial, accessibility, and performance pass.
- Steam Coming Soon page submitted only when screenshots and description accurately represent the product.

### M3 — Public demo (4–6 weeks)

- Three-shift demo target complete.
- At least two rounds of external playtesting.
- Packaged build tested on multiple PCs and clean user accounts.
- Crash/error reporting and feedback link present.
- Base store page is public and the demo links clearly to wishlist/full game.

### M4 — Next Fest candidate

Do not use the game's one Next Fest appearance until the demo is stable and visually marketable. October 2026 is too close to the current recovery state. **February or June 2027 is the safer conditional target**, chosen only after M3 is genuinely complete.

Steam currently runs Next Fest three times per year and permits each title to participate once. It requires a public store page and playable demo: [Steam Next Fest documentation](https://partner.steamgames.com/doc/marketing/upcoming_events/nextfest).

### M5 — Launch production

- Expand only content proven by demo retention and feedback.
- Complete story, progression, launch anomaly/car envelope, localization-ready text, achievements, credits, and ending states.
- Run beta, compatibility, performance, save-migration, and release-candidate testing.
- Price is decided from final content depth and current market research, not the old draft.

---

## 9. Difficulty, shift, and progression design

Difficulty should increase by layering known ideas, not by hiding information.

### Suggested shift curve

1. **Shift 1 — Learn the ritual:** VIN mismatch, obvious damage, one tool, generous time.
2. **Shift 2 — Check two sources:** document and physical clues can disagree.
3. **Shift 3 — Noise:** clean cars contain harmless oddities; evidence remains unambiguous.
4. **Shift 4 — Combined cases:** two anomalies or a distraction plus one real violation.
5. **Later shifts — Consequence pressure:** quotas, time, recurring customers, costly upgrades, and moral choices.

### Fairness rules

- Teach every evidence language safely before testing it under pressure.
- Never require a tool the player could not reasonably obtain.
- Every wrong verdict explains the evidence after the decision.
- Random combinations must pass compatibility validation.
- A subtle clue must be observable at supported graphics settings and without relying only on color.

### Economy

Income creates choices, not grinding. Upgrades should change inspection strategy:

- Better UV lamp reveals weaker markings.
- Inspection mirror reaches underbody slots.
- Reference terminal reduces document lookup time.
- Garage lighting improves visibility but has operating cost.

Avoid percentage-only upgrades that do not change player behavior.

---

## 10. UX, accessibility, and product polish

Required for the demo:

- Main menu, pause, resume, restart shift, settings, quit.
- Master/music/SFX/voice volume sliders.
- Mouse sensitivity, invert Y, FOV, head-bob/motion toggle.
- Rebindable essential controls or a clear alternate control scheme.
- Subtitle/text size and high-contrast UI options.
- Clues distinguishable without color alone.
- Persistent objective, current rule summary, and readable interaction prompt.
- Audio cues for engine state, panel latch, tool mode, decision, and customer movement.
- Save at shift boundaries; never trap the player in a broken active-car state.

The UI should support observation, not announce the anomaly. It may identify an interactable part, but it should not tell the player what is wrong with it.

---

## 11. Playtesting and metrics

### Playtest cadence

- M0: developer regression after every core-system change.
- Early M1: one new external player per week.
- Late M1: five-player structured test.
- M2/M3: two larger rounds with fresh players from the target audience.

Watch silently. Record where players look, hesitate, misinterpret, become stuck, or stop caring. Ask questions after play, not during it.

### Internal targets, not industry benchmarks

- 100% of test sessions complete the first car without a blocker.
- At least 80% understand the basic inspect–compare–decide loop after the tutorial.
- At least 70% of demo starters finish Shift 1.
- Median demo session target: 30+ minutes.
- 99%+ crash-free packaged sessions during the final demo test round.
- Zero unresolved critical bugs and zero known car-cycle blockers at release candidate.

Qualitative success question: **“Did you have a moment where you noticed something yourself and felt clever?”** If not, more content will not save the design.

---

## 12. Steam and marketing workback

### Coming Soon page gate

Publish only when the title, visual identity, core feature set, and representative screenshots are stable. Steam notes that a long Coming Soon period is useful, but changing the product after attracting early wishlists can confuse customers. Valve requires the page for at least two weeks before release and recommends allowing store review time: [Coming Soon documentation](https://partner.steamgames.com/doc/store/coming_soon).

### Store asset checklist

- 5–8 clean 1920×1080 or higher 16:9 screenshots showing real gameplay.
- Gameplay trailer whose opening seconds show arrival → physical inspection → discovery → verdict.
- Current required capsules: header 920×430, small 462×174, main 1232×706, vertical 748×896.
- Library capsule 600×900, hero 3840×1240, and readable logo asset.

Confirm dimensions before final export against [Steam graphical asset requirements](https://partner.steamgames.com/doc/store/assets).

### Screenshot shot list

1. Car entering through the exterior garage door.
2. Inspector opening a correctly animated trunk.
3. Flashlight or UV tool revealing evidence.
4. Manifest and physical VIN comparison.
5. Subtle wheel/body anomaly without UI spoilers.
6. Customer consequence or confrontation.
7. End-of-shift summary and upgrade choice.
8. Atmospheric exterior/garage hero shot.

### Demo release rules

The base game page should already be public so demo players can wishlist. After releasing the demo, republish the base page so its demo button appears. Steam explains the demo-to-full-game link and store setup in [Steam Demos documentation](https://partner.steamgames.com/doc/store/application/demos).

### Next Fest workback

- Before registration closes: correct tags/categories and a visible gameplay trailer.
- Five weeks before event: enter Developer Preview with a near-final build.
- Four weeks before: submit the demo if seeking press-preview eligibility.
- At least two weeks before: final review submission and store/demo configuration.
- Keep additional buffer because Steam review is not a full bug test.

Marketing begins during M1 with short, truthful clips of satisfying inspection moments. Do not record staged features that the public build cannot reproduce.

---

## 13. Content pipeline

### Adding a vehicle

A new vehicle does not join the roster until it has:

1. Legal asset provenance and documented license.
2. Correct scale, root, forward axis, parking offset, and bounds.
3. Four wheels mapped with radius, spin axis, and direction.
4. Supported panels with real hinge pivots and closed/open transforms.
5. Body/panel collision profiles.
6. Inspection points and supported evidence slots.
7. LOD/material/performance review.
8. Arrival, parking, inspection, and departure tests.
9. Ten-cycle regression pass.

Assets modeled as repair-shop props—with detached wheels, open bind poses, or embedded repair objects—remain environmental props unless rebuilt properly.

### Adding an anomaly

An anomaly does not ship until:

- It can be generated from a stable data row.
- Its clue is visible/readable and fair.
- The correct verdict is deterministic.
- It cannot occupy an incompatible car/slot.
- Clean variants cannot accidentally resemble it.
- It has tutorial, normal, and combined-case tests.
- Its feedback explains the result after judgment without spoiling future cases.

---

## 14. Source control and change discipline

- One issue per branch/commit where practical.
- Tag every user-verified visual checkpoint.
- Before a risky experiment, preserve a runnable checkpoint.
- Never claim “fixed” without naming the test performed and result.
- Do not overwrite user-authored assets or unrelated dirty files.
- Do not add a runtime plugin for a Blueprint problem without documenting why Blueprint is insufficient.
- If a fix fails twice, stop changing numbers and isolate the system in the test map.
- A regression in Gate A blocks merging, even if the new feature works.

### Bug priority

- **P0:** project cannot open/package; save corruption; data loss.
- **P1:** car disappears/flips/shakes, cycle blocks, wrong actor replaces car, player trapped.
- **P2:** wrong panel opens, panel collision fails, wheel animation wrong, evidence impossible.
- **P3:** visual/audio polish, minor alignment, copy and balance.

All P0/P1 bugs block feature work and release builds.

---

## 15. Immediate next actions

Execute in this exact order:

1. Create a safety branch/tag for the current state.
2. Review and select the last verified trunk/panel checkpoint.
3. Remove duplicate/proxy movement ownership and confirm one visible car actor.
4. Build the minimal car-cycle test map.
5. Make SUV01 pass Gate A—10 consecutive cycles.
6. Repair interaction hit identification and moving-panel collision.
7. Make SUV02 pass the same component contract; do not special-case it in the manager.
8. Pass Gate B with 20 alternating cycles.
9. Reconnect one anomaly and one decision to prove the complete M0 loop.
10. Package and pass Gate C before any city, roster, or progression expansion.

---

## 16. Definition of success

The next success milestone is not “more features.” It is this:

> A new player watches one believable car drive into the garage, inspects it without fighting the controls or geometry, notices evidence, makes a decision, watches that same car leave, and immediately wants to inspect the next one.

When that experience survives repeated packaged-build testing, INSPECTION STATION is ready to become a full game. Until then, stability and clarity are the product.
