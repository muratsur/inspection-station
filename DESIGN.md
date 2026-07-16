# INSPECTION STATION — one-page design doc
*(working title — candidates: "Inspection Station", "PASS / FAIL", "Lemon Law", "Final Inspection")*
*v0.1 — 2026-07-10 — Murat Surenler / Ramline Games. UE 5.8, Steam PC, $14.99–19.99.*

## The hook (one sentence)
**Papers, Please — but the papers are cars:** you run the last state inspection garage in a corrupt town, and every car that rolls in is either clean, a death trap, or hiding something.

## The fantasy
Night shifts in a photoreal, grimy inspection garage. Flashlight, lift, paperwork. You're underpaid, the town is crooked, and *you* decide what's roadworthy — and what gets reported to the police.

## Core loop (one car ≈ 3–6 minutes)
1. **Car rolls in.** Driver hands over documents (registration, title, inspection history) with a short text exchange — sometimes friendly, sometimes nervous, sometimes a threat or a bribe folded into the papers.
2. **Document check.** Cross-reference VIN plate vs. title vs. the state database terminal. Dates, names, stamps.
3. **Physical inspection.** Walk around, kick the tires, open hood/trunk/doors, raise the lift, check underneath. Tools gate depth: flashlight → mirror → OBD reader → UV lamp → borescope (bought with earnings).
4. **The find (or not).** Most cars are clean or just worn. Some hide the good stuff — see Anomalies.
5. **DECISION: PASS / FAIL / REPORT.** Pass a death trap → it crashes, news reaches you next shift. Fail a clean car → complaints, lost pay. Report → police come; report wrongly → enemies.
6. **Payment + consequences roll forward** into the day economy and the story.

## Day structure (the Contraband Police economy)
- A shift = 6–10 cars. End-of-day ledger: inspection fees, bribes taken (or not), fines for mistakes.
- Money buys tools, garage repairs, and pays off the debt the previous owner left you (the pressure clock).
- Story arrives *through the cars*: a stolen-car ring, a missing person, a cop who asks you to look the other way. 3 endings: clean, crooked, informant.

## First 10 anomalies (launch target: ~25)
1. VIN plate re-stamped — numbers don't match title under UV
2. Contraband bricks in the door panels (weight/sound off when door closes)
3. Odometer rollback — wear on pedals/wheel contradicts 40k miles
4. Sawn-off catalytic converter (stolen), fresh weld marks underneath
5. Brake lines "repaired" with garden hose — deathtrap, no crime
6. Trunk floor false bottom — cash, or something worse
7. Flood car — waterline silt in the spare-wheel well, rusted seat rails
8. Frame damage hidden with fresh undercoat (accident write-off resold)
9. Plates/registration belong to an identical car — cloned vehicle
10. Something alive in the trunk. (The TikTok one.)

## Scope guardrails (the whole strategy)
- **ONE location:** garage interior + forecourt. No driving. No open world. Ever.
- Photorealism via **Megascans/Fab** exclusively; cars from marketplace packs, modular damage/contraband props.
- Dialogue = text cards (Papers-Please style), no voice acting at launch.
- Blueprint-first; C++ only if profiling demands it.
- Depth comes from the anomaly/decision system, not content sprawl. (Lushfoil lesson: photoreal solo = 3 years *unless the world is one room*.)

## Marketing (day-one activity, not post-launch)
- Bodycam-style vertical clips of inspection finds from the first playable week — the "what's in THIS one" reveal is the clip.
- Steam page live at vertical slice (~6 weeks). Wishlist target before launch: 50k+.
- Free demo → **Steam Next Fest** (Oct 2026 if vertical slice lands, else Feb 2027). Demo = 3 shifts, ends on a cliffhanger find.

## Milestones
- **M0 — Proof (2 weeks):** one garage, one car, one anomaly (#2), walk + lift + decide. Post first clip.
- **M1 — Vertical slice (6 weeks):** full loop, 5 anomalies, day economy, first story beat.
- **M2 — Steam page + demo build.**
- **M3 — Next Fest.**
- **M4 — Launch** (EA or 1.0 decided by wishlist velocity).

## Hard constraints
- Road Rage owns the calendar through the July 20 production application and v51. This project pauses on any Road Rage fire.
- Every milestone must produce a postable clip. If it can't be shown, it's not a milestone.
