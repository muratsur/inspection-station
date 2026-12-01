# Removing the ExhaustRepair anchor

> **Do not remove it.** `ExhaustRepair` is not a leftover: it places the exhaust case (silencer, hangers,
> pipe and the contraband parcel) on the exhaust line, behind the real muffler at (-110, 38, 46), and the photo
> evidence measures from it. Sitting at identity was the bug: the parcel hung at the car's centre. The
> removal script now refuses to run while the anchor is placed.

`ExhaustRepair` in `BP_InspectableCar` is a bare `SceneComponent`: identity transform under `CarMesh`,
no mesh, and the parent of the twelve exhaust-repair props (`HangerEar0/1`, `HangerFoot0/1`,
`HangerReturn0/1`, `HangerSaddle0/1`, `ReplacementSilencer`, `StrappedParcel`, `WeldBead0/1`).

It cannot be deleted until four graph nodes stop reading it. Graph nodes are not reachable from
Python in this engine build (`EdGraph` exposes no nodes), so these four edits are manual. They were
located by exporting both assets to text (`Scripts/ExportBlueprintText.py`) and parsing the export
(`Scripts/ParseAnchorNodes.py`); both can be re-run if the graphs change.

## The four nodes

| # | asset | graph | node | feeds |
|---|-------|-------|------|-------|
| 1 | `BP_InspectableCar` | ubergraph page `ReceiveBeginPlay` (the BeginPlay chain) | `K2Node_VariableGet_0`, a `Get ExhaustRepair` | `K2Node_CallFunction_0`, the ubergraph entry chain |
| 2 | `BP_InspectableCar` | same page | `K2Node_VariableGet_7`, a `Get ExhaustRepair` | `K2Node_CallFunction_4`, a `BreakVector` (it reads the anchor's location) |
| 3 | `WBP_HUD` | `Construct` | `K2Node_VariableGet_5`, `Get ExhaustRepair (Car)` | `BreakVector` and `Not_PreBool` |
| 4 | `WBP_HUD` | `Construct` | `K2Node_VariableGet_6`, `Get ExhaustRepair (Car)` | `SelectString` and `Not_PreBool` |

Node names are the ones in the export; in the editor each appears as a component `Get` node labelled
`ExhaustRepair` (in the widget, `Get ExhaustRepair (Car)`). To be sure you have them all, select
`ExhaustRepair` in the blueprint's Components panel and use **Find in Blueprint** / **Reference
Viewer**: it should list exactly these two graphs, plus the two widget nodes.

## Rewiring

The reads are of the anchor's **location** and of its **existence** (`Not_PreBool` on a validity
check). Both still work if the nodes point at a component that remains in the same place:

- Car blueprint: repoint nodes 1 and 2 to `CarMesh`, or to `ReplacementSilencer` if the repair task
  should aim at the silencer rather than the bay.
- `WBP_HUD`: repoint nodes 3 and 4 the same way, so the widget's prompt still tracks the car.

If the repair task should keep a dedicated anchor, keep the component and rename it to
`ExhaustRepairTask` instead — but note the rename breaks these four references too, so the rewiring
is required either way.

## Then run

```
Scripts/RemoveExhaustRepairAnchor.py
```

It re-parents the twelve props to `CarMesh` (the anchor is at identity, so nothing moves), deletes
the anchor, asserts it is really gone, compiles, and **saves only if the compile is clean**. If the
four nodes are still in place it prints `REPAIR_ABORT compile failed; nothing saved` and leaves the
asset untouched. It is idempotent: a second run reports `REPAIR_ALREADY_GONE`.

Afterwards: run `Scripts/BuildCarUnderbody.py` (its own gate re-checks shell clipping on both
variants and the part-overlap baseline), then re-capture both variants with
`Scripts/CaptureUnderbodyVariant.py`.

## Component counts

`k2_gather_subobject_data_for_blueprint` is not a component count. On the real blueprint and on the
duplicate alike it returns **290 handles for 146 parts**: 144 names come back twice, each pair
resolving to the *same* object path (for example `…:BoxMesh_GEN_VARIABLE` twice), i.e. a template and
its generated-class instance. The 146 used elsewhere in this project is the deduplicated name count.
Measured: real asset loaded 290 handles / 146 names / 144 repeated objects; duplicate just created
290/146; duplicate after saving 290/146; duplicate reloaded in a second clean process 290/146; real
asset in that second process 290/146. So the copy is faithful and the gather double-counts
identically on both — nothing was inflated in the duplicate.

Anything that needs a component list keys by name (`Scripts/subobject_census.py`, `unique_handles`),
and the census prints handles, unique names and repeated objects side by side so the two numbers are
never confused again.

## Dry run

`REPAIR_DRYRUN=1` points the script at a duplicate instead of the real blueprint, so the abort path
can be exercised safely. The flag exists rather than a target path because an `/Game/...` value
passed as an environment variable through Git Bash is rewritten into a Windows path and loads
nothing at all. Sequence: `Scripts/MakeRepairDryRunCopy.py` duplicates the car to
`/Game/Temp/BP_InspectableCar_RepairDryRun`, then `REPAIR_DRYRUN=1` runs the removal against it. With
the four nodes still in place it
re-parents the twelve, deletes the anchor in memory, fails the compile with two
`is not a SceneComponent` errors, prints `REPAIR_ABORT`, and saves nothing — both asset hashes stay
unchanged. Latest run: `DUPLICATE_COMPONENTS source_unique=146 copy_unique=146 match=True`,
`REPAIR_CHILDREN 12`, `REPAIR_COMPILE False` with two `is not a SceneComponent` errors,
`REPAIR_ABORT`, and both asset hashes identical before and after. A target path the shell mangles now
aborts loudly (`REPAIR_ABORT asset did not load`) instead of looking like a clean blueprint.

## Running scripts and exit status

The editor used to segfault on shutdown with `Assertion failed: Index >= 0` inside
`UCesiumGaussianSplatSubsystem::Deinitialize()` (126 of the 197 dumps in `Saved/Crashes`), and it did
so *after* the script had written its markers, so a successful run reported 139. `Scripts/ue_run.sh`
now passes `-DisablePlugins=CesiumForUnreal`: with the flag the Cesium module is never loaded (the
three remaining log lines are the command-line echo and a plugin-manager notice), no new Cesium dump
has appeared, and four light runs plus a full rebuild all exited 0.

Captures used to die the same way after writing their markers, and now exit cleanly. What was found:

- The crash is at shutdown, not during capture. `UB_CAP_DONE <n>` is written, the play session ends,
  the log reaches `LogExit: Preparing to exit.`, and only then does the access violation land, with
  `python311.dll` and `UnrealEditor-PythonScriptPlugin.dll` frames. So it is Python finalization, not
  the stage loop.
- Quitting is not the trigger. Ending play from the tick itself, from 60 or 300 ticks later, dropping
  the spawned `SceneCapture2D` and lamp first, and not calling `quit_editor()` at all all still died;
  a deferred quit alone only moved the crash later.
- Screenshots are not required, and a session length alone does not explain it. A no-`Shot` probe
  exited 0 at 30 s, 60 s, 65 s and 70 s of play and died at 75 s, 85 s and 90 s, and a staged no-shot
  run at ~133 s died too; but a 48 s session that did take screenshots also died, and so did 52 s
  and 66 s ones. Removing the closing G press that lowered the lift changed nothing, so the
  `PressKey` path through `SlateInspectorToolset` is not it either.
- What fixes it is dropping the Python references before the editor exits. At the end the script
  unregisters its tick callback, asks for play to end, waits until `get_game_world()` returns nothing,
  clears `state`, pops every module-level Unreal wrapper (`camera`, `lamp`, `carbp`, `level`, `ed`,
  `editor_actors`, `mesh`), runs `gc.collect()`, prints `UB_CAP_REFS dropped=6 gc=<n>`, and lets the
  command-mode editor exit by itself. Freeing those wrappers while the engine is alive is the fix;
  freeing them during interpreter finalization was the crash. Four consecutive part runs after the
  change exited 0 with no new dump.
- No readable stack is available here: `Engine/Binaries/Win64` holds only the three `UnrealGame*.pdb`
  stubs, there is no `symchk`, `symbols.unrealengine.com` does not resolve, and the dumps list zero
  modules, so even the faulting image cannot be named. The only route to a readable stack is the
  Launcher's **Unreal Engine 5.8 → Options → Editor symbols for debugging** component (multi-GB;
  ~35 GB free on C:). No symbol-side helper is kept in `Scripts/`, because a PDB GUID lookup and an
  address-to-module map both need things this machine cannot provide.

`Scripts/run_capture.sh` exits 0 only when both halves print their marker and both sessions shut
down cleanly, so a capture status is meaningful again. Override the Cesium flag with
`UE_DISABLED_PLUGINS=` (empty) for a run that needs Cesium.

## The capture, cut in two

One stage list, run as two play sessions, each far below the length at which shutdown died:

- `CaptureUnderbodyVariant.py` reads `UB_CAPTURE_PART`. `1` runs stages 1-12: rear, whole-chassis,
  front, axle and axle-parts shots with the shell toggled, ending with the shell shown. `2` runs stage
  13 to the end: the tank aim and shot, the tank-only isolation (re-aimed tighter, `fov 28`), the
  body-on set-up with the lamp, the five `tankbody` sightings and shots, and the `fov 90` restore. `SPLIT = 13` is the first stage of
  part 2 and is the tank aim itself, so an aim stage and the shots it frames always share a session
  (from 15, `tankonly` was shot with no aim and the shell back on). Without
  `UB_CAPTURE_PART` — or with anything but `1` or `2` — the script prints `UB_CAP_FAIL` and stops
  instead of running the whole list in one ~105 s session, which is what used to die.
- Each session repeats the staging (widget removal, variant reset, the G press, the wait for the
  lift), because each one starts a fresh PIE world. The per-stage settle is `DWELL = 2.0` s, which
  keeps each half near 46 s; at 3 s the halves were ~65 s and part 2 still crashed.
- Each part prints `UB_CAP_DONE <variant> part=<n> elapsed=<s>`. Latest run (variant 1): part 1
  `elapsed=42.9` and part 2 `elapsed=55.3`, both exit 0, no new dump, all twelve frames written.
- Nine frames are measured as they are written — `parts`, `axleparts`, `tank`, `tankonly` and the
  five `tankbody` shots — in the same tick as `Shot`, so it costs no stage and no settle time. Each
  prints `UB_FRAME <shot> fill=<w>/<h> edge=<clearance> fov=<f> blocked=<names>`: the
  subject (every underbody part for the two chassis frames, the tank group for the tank frames)
  projected through the camera that took the frame, `fill` its angular width and height as a fraction
  of the frame, `edge` the clear frame under it. `blocked` is what stands in front — level geometry,
  the lift arms included, named by actor and the component that was struck; plus the shell and the
  driver mesh in a shell-off frame; plus any underbody part but the tank in `tankonly`. A frame that
  fails also prints one `UB_HIT` per blocked probe — probe index, corner, actor, label, where the
  line was stopped and whether the component is drawn — so a failure says what did it without a
  re-run. `MEASURED` holds each frame's floor, and the run
  fails (`UB_CAP_FAIL`, so `run_capture.sh` exits non-zero) when a fill is under its floor, `edge` is
  under `FRAME_EDGE_MIN` 0.02, or `blocked` is not empty. Measured on variant 1 with these floors:
  `parts` 0.52/0.42 edge 0.46, `axleparts` 0.65/0.55 edge 0.16, `tank` 0.52/0.67 edge 0.09,
  `tankonly` 0.74/0.98 edge 0.09, `tankbodyA` 0.23/0.37 edge 0.26, `B` 0.28/0.55 edge 0.15, `C`
  0.26/0.30 edge 0.30, `D` 0.52/0.67 edge 0.07, `E` 0.27/0.35 edge 0.25, every one `blocked=none`,
  and the floors sit 0.06 to
  0.16 under them. Both failure sides have been seen: a `tankonly` shot at fov 40 (fill 0.51) and a
  50 cm cube across its sight line (`blocked=StaticMeshActor_1252:8`) each fail the run.
- The projection reads the viewport, not a remembered number: the fov comes from the player camera
  manager (`get_fov_angle()`) and the eye and view axes from the same manager's camera location and
  rotation. Measuring from the pawn instead (`get_actor_location() + 62 cm`, the control rotation)
  was what the first numbers used, and it is not the view that renders: the pawn's view trails the
  rotation it is given, so `tankonly` measured edge 0.10 one run and 0.54 the next, and a frame came
  out `fill_h 19.99` when the viewport size was read in the same tick as `Shot` (which reconfigures
  the Slate window as it takes the shot — the size is now read before the command). On the camera the
  same run repeats to the printed digits.
- The floors are re-derived from the camera basis, and two aims moved with it: `tank` now aims 5 cm
  below the tank centre (`tankonly` 13 cm, was 6) and `tankbodyD` aims 5 cm below `TANK_AIM`, because
  the box's near-bottom corner sat on or past the bottom edge (edge 0.01, -0.07, -0.01) once it was
  measured from the view that actually renders.
- The car answers traces with exactly one collider: every car hit reports the component
  `CollisionBox`, the car's hull. The tank, the crossmembers, the shell and the wheels have no
  collision at all — the shell mesh (`CarMesh`) is `NO_COLLISION` and has a physics asset
  (`SK_SUV01_Rigged_Physics`), and turning query-only collision on for it for the length of the
  measurement produced no hits in PIE, so it was removed again. A nearest-hit trace is also not
  enough on its own for this reason: the hull answers for everything inside it, which is why the
  measurement takes the whole line (`line_trace_multi_for_objects`) and can reach whatever is behind
  the hull. A car hit is therefore never counted: the code skips it and reads on, because the hull
  names no part. The naming path that would have reported a drawn shell or wheel (`shell_hit_name`)
  was removed once that collision experiment showed it could never fire — a function that always
  returns nothing is a lie about what the check covers. The practical consequence, on either
  variant: a shell panel or a wheel standing between the eye and the tank cannot be named today, so
  it is not reported in `blocked` — the five body-on `tankbody` frames are guarded by the fill, the
  edge and the visibility lists, not by an occlusion test. Naming one needs collision on the shell
  and wheels, or a check built on the physics asset's per-body geometry.
- Fixed: variant 2's `tank` frame used to report `blocked=StaticMeshActor_1242:1` and fail part 2,
  while variant 1 measured the same fill and edge with `blocked=none`. The actor is one of the ten
  `LiftCarriage` actors of the bay lift (`BP_BayLift`, moved only in Z by `UpdateServiceLift`), here
  `CarLift_lift_007`, a pad plate 59.4 x 20.6 x 14.2 cm. `UB_HIT` puts the crossing at (402.2, 493.2,
  221.7), 23 cm short of tank-box probe 1, the rear-left-top corner at (409.5, 472.2, 226.8). Subject
  box and eye are identical on both variants (427.5, 510, 216.5 and 333.2, 692, 173.1), so the
  difference was the lift: carriage height is 205 + `ContactTravel`, 12.38 on variant 1 and 2.92 on
  variant 2, because each car's floor pan at the pad centres is at 36.78 and 27.32 — so the same
  plate sat 9.5 cm lower on variant 2, astride the sight line, while on variant 1 the line passed
  under its bottom edge.
- The plates reached 8.7 cm inboard of the sill line (x 398, the floor pan's edge) — to x 406.7,
  which is 2.8 cm short of the fuel tank's box at 409.5 — so the left pair was trimmed back to the
  sill: `Scripts/InspectLiftPads.py` first confirmed each pad is its own actor with its own mesh
  (`SM_CarLift_lift_006`..`_009`, one transform at 153,269,0, yaw 90, scale 0.5, geometry baked into
  the mesh), so no arm is touched. `Scripts/TrimLiftPads.py` then derives the trim from that
  geometry (`world_x = loc.x - scale.y * mesh_y`): scale Y 0.5 -> 0.4263 and a +28.7 cm shift, which
  lands the inner edge on 398.0 and leaves the outer edge at 347.3 and the pad top at 24.4. Only
  pads 006/007 (the left pair) are trimmed; 008/009 start at x 507, already outboard of the sill.
  The right pair was mirrored to match: 507.0..566.4 -> 502.0..552.7, the same 50.7 cm as the left
  and inner edges on both sill lines, so the lift is symmetric (left 347.3..398.0, right
  502.0..552.7, each 102.7 cm from the car's centre). The pads carry a raised contact cap at their
  inner end, and trimming moves it: `TestServiceLift.py` sampled the right pads at a fixed x 517,
  which after the mirror sits 15 cm in from the inner edge on the flat plate (top 15.13) instead of
  on the cap, so its sample now follows the cap at the mirrored 397/503 — the assertion is
  unchanged, only where it looks.
  The level backup before the change is `Saved/ServiceLift/Lvl_Garage.before_pad_trim.umap`.
  `TestServiceLift.py` now checks the contact itself rather than trusting the travel constants: at
  each pad's own contact point the shell mesh (which has no collision to trace against) is copied
  out and probed with a ray fired upward, and the run fails unless the body's underside comes within
  `-0.5..1.0` cm of `pad top + travel`. Variant 1 measures 36.78 at x 397 **and** 503, variant 2
  27.32 at both, against needs of 36.74 / 27.28 — a 0.05 / 0.04 cm gap on all four points. x 517
  reads the same (27.31 on variant 2), so the sample point's move is immaterial: the rocker is flat
  across the sill.
  The review set could not show that junction before: every body-on eye sits left of x 450 because
  the exhaust does, so the right sill's pad was always behind pipes, tyre or post. `tankbodyE`
  mirrors `tankbodyA`'s eye across the centreline (eye x +60, y +300, fov 50, same aim as A, which
  is the frame that reads the left junction clearly) and is watched like the others: fill 0.27/0.35
  edge 0.25, sight 5/9 of the tank, floor 0.21.
  `Scripts/TestServiceLift.py` passes: pad tops 24.36 at all four sampled centres, car to 205
  with the arms at 217.38 on variant 1 and 207.92 on variant 2, and a clean lowering. Nothing about
  the measurement was relaxed on the way: probes, the `blocked` rule, the floors and the pit stands
  are all unchanged, and both capture halves now pass on both variants with `blocked=none`
  everywhere (variant 1 42.9 / 55.3, variant 2 42.9 / 55.3, no new dump).
- A failing run ends play through the same shutdown as a good one, so it leaves no dump either:
  `UB_CAP_FAIL` is followed by `UB_CAP_QUIT` and `UB_CAP_REFS` and the editor exits 0.
- The stage that pressed G to lower the lift at the end is gone: PIE throws the world away, so the
  capture now ends after the `fov 90` restore, and the script no longer calls `quit_editor()` — the
  command-mode editor exits on its own once the script ends.
- The car carries a dressed skeletal mesh (`Josh`) that stands between the camera and the car: it
  goes with the shell, hidden while the shell is hidden (the whole-chassis, axle-parts and tank
  shots) and shown again with it, so no shell-off frame has a person in it (`UB_CAP_TANK ...
  people_hidden=<n>`).
- `Scripts/run_capture.sh <variant>` runs the two parts in order, stops at the first failure, and
  keeps both logs (`Saved/Logs/run_CaptureUnderbodyVariant_part1.log` and `..._part2.log`, via
  `UE_LOG_SUFFIX` on the runner).

```
Scripts/run_build.sh             # rebuild + clipping/overlap gate, exit 0 only on UB_VERIFY_PASS
Scripts/run_capture.sh 2         # both capture sessions, exit 0 only if each one passes
Scripts/ue_run.sh Scripts/MakeRepairDryRunCopy.py 'DUPLICATE_SAVED True'
REPAIR_DRYRUN=1 Scripts/ue_run.sh Scripts/RemoveExhaustRepairAnchor.py 'REPAIR_SAVED|REPAIR_ALREADY_GONE' 'REPAIR_ABORT'
```

It prints one `UE_RUN ... verdict=... editor_exit=... status=...` line and exits 0 pass, 1 fail
marker, 2 no marker at all, 3 editor died with no marker, 4 pass and fail markers both present.
