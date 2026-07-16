# M0 BUILD PLAN — one garage, one car, one anomaly (2 weeks)
*Target: a first-person walkable photoreal garage, one car with openable doors/hood/trunk, anomaly #2 (contraband in door panel), PASS/FAIL/REPORT decision — and one postable clip.*

## 1. Fab / Megascans shopping list (all free tier first)
Open Fab (fab.com or the launcher tab), filter **Free** + **Unreal Engine**, grab:

**Environment (Megascans):**
- Surfaces: `concrete floor polished`, `concrete wall painted`, `galvanized metal`, `corrugated metal` (shutter door)
- Decals: `oil stain`, `grime`, `tire marks`, `paint spill` — grime sells the realism more than geometry does
- 3D props: `workbench`, `tool cabinet`, `barrel`, `tire`, `pallet`, `fire extinguisher`, `fluorescent light fixture`

**Search terms for prop packs:** "garage props", "workshop pack", "auto repair", "car service station"

**The car (M0's hard requirement):** needs *openable* doors/hood/trunk — search Fab: "sedan openable doors", "drivable car blueprint", "car interior detailed". A paid $20-40 pack with proper door hierarchies is worth it over a free welded-shut mesh. Buy ONE car for M0.

**The two-post lift:** rare on marketplaces — Plan A: search Fab "car lift / two post lift"; Plan B: model a simple one in Blender (we have Blender MCP wired) — it's two columns + two arms, an hour of work; it only needs to look right and move up/down.

**Lighting mood:** night shift. Lumen + a few fluorescent fixtures + one flickering light + volumetric fog at low density = the Quarantine Zone look for free.

## 2. Blueprint architecture (M0 scope only)
Built on the First Person template (movement/camera free).

- **BP_InteractComponent** (on the player): line trace from camera, `IInteractable` interface → everything below implements `Interact()` + `GetPrompt()`.
- **BP_InspectableCar**: the car actor. Openable panels as child components rotated via Timelines. Holds `AnomalySlots[]` (scene components marking where anomalies can spawn: door panels, trunk floor, engine bay, underside).
- **DT_Anomalies** (DataTable, drives everything): row = anomaly id, display name, slot type, evidence mesh, detection method, severity (fail vs report). M0 has ONE row: `contraband_door_panel`.
- **BP_Anomaly**: spawned into a slot from the table row; reveals evidence mesh when its panel opens; reports itself found.
- **BP_CarLift**: interactable; Timeline moves car+lift up/down; player can walk under.
- **WBP_Clipboard**: toggled with Tab — shows car documents (fake for M0) + three buttons: **PASS / FAIL / REPORT** → fires result event.
- **BP_ShiftGameMode**: spawns car with anomaly, receives decision, shows verdict (correct/wrong), resets. That's the whole M0 loop.

## 3. Build order (do it in this sequence)
1. Garage blockout: BSP/cubes for walls, floor, shutter — get the SPACE right first
2. Megascans materials + props + night lighting pass → first screenshot test
3. Buy/import the car, wire openable panels via BP_InteractComponent
4. BP_CarLift (Blender model if Fab has nothing)
5. Anomaly system (DataTable + BP_Anomaly) with contraband-in-door
6. WBP_Clipboard decision UI + GameMode verdict
7. **Record the clip**: flashlight on, open door panel, find the bricks, press REPORT. Vertical, 20 seconds, bodycam-ish head bob.

## Rules of engagement
- Blueprint only. No C++ in M0.
- No menu, no save system, no settings screen. Game boots straight into the garage.
- Any task that doesn't serve the clip gets cut.
