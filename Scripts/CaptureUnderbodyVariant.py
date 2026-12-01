"""Capture one car variant's underbody through a SceneCapture2D anchored to the car.

Variant index comes from Saved/Underbody/variant.txt (default 1). Every stage is one tick: the
screenshot is written a frame after the console command that asks for it, so a stage never changes
the pose and shoots in the same tick.

The shutdown crash needs more than ~70 s of play (EXHAUST-REPAIR-REMOVAL.md), so
Scripts/run_capture.sh runs this script twice: UB_CAPTURE_PART=1 for the stages before SPLIT and 2
for the rest. Without that variable it refuses to run: the whole list in one session is ~105 s and
dies at shutdown.
"""
import gc
import itertools
import math
import os
import sys
import time
import traceback
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from underbody_checks import PREFIXES, _inside, _shape, parts_under

TANK = ("FuelTank", "TankStrap", "FillerNeck")
TANK_AIM = (-22.5, 50.0, 10.5)  # tank centre as a world offset from the car origin
# Pit-floor standing points for the body-on tank shot: world offsets from the car origin with the fov
# that frames the tank, and how far below the tank centre to aim. Behind the bay at two distances,
# and one wider; D is close and narrow, so it aims lower to keep the tank's box off the bottom edge.
BODYON_EYES = [(-60.0, 300.0, 50, 0), (-30.0, 235.0, 50, 0), (-140.0, 300.0, 55, 0),
               (-110.0, 220.0, 40, 5),
               # E mirrors A across the car's centreline: every other body-on eye sits left of x 450
               # because the exhaust does, which left the right sill's lift pad hidden behind pipes,
               # tyre and post in every frame of the set. From the right, the same junction as A's.
               (60.0, 300.0, 50, 0)]
BODYON_NAMES = "ABCDE"

TANKONLY_FOV = 28  # narrow enough that the isolated tank fills the frame
TANKONLY_DROP = 13  # aim this far below the tank centre, keeping its skid plate off the bottom edge
FRAME_EDGE_MIN = 0.02  # clear frame under the subject, as a fraction of the frame height
# Frames that get measured: shot name -> (subject, minimum fill each way, shell must be off, alone).
# "chassis" is every underbody part, "tank" the tank group; "alone" means nothing else from the
# car may be visible. A tankonly shot at fov 40 measures 0.51, so the tank floor sits above it.
MEASURED = {
    "parts": ("chassis", 0.36, True, False),
    "axleparts": ("chassis", 0.50, True, False),
    "tank": ("tank", 0.44, True, False),
    "tankonly": ("tank", 0.64, True, True),
    "tankbodyA": ("tank", 0.17, False, False),
    "tankbodyB": ("tank", 0.22, False, False),
    "tankbodyC": ("tank", 0.19, False, False),
    "tankbodyD": ("tank", 0.44, False, False),
    "tankbodyE": ("tank", 0.21, False, False),  # measured 0.27/0.35: the tank is off-centre here
}

STAGES = [
    ("lift",),                              # index 0 is the staging above, never run from here
    ("aim", (0, 300, 0), (0, 0, -10)),      # rear of the raised car
    ("shot", "rear"),
    ("shell", False),
    ("shot", "parts"),                      # the whole chassis, shell hidden
    ("shell", True),
    ("aim", (0, -300, 0), (0, 0, -10)),     # front
    ("shot", "front"),
    ("aim", (0, 265, 0), (0, 145, 0)),      # rear axle, from behind the overhang
    ("shot", "axle"),
    ("shell", False),
    ("shot", "axleparts"),
    ("shell", True),
    ("tank", 40, 5, "TANK"),                # shell and driver off, aimed at the tank
    ("shot", "tank"),
    ("others", True),                       # every underbody part but the tank off
    ("tank", TANKONLY_FOV, TANKONLY_DROP, "TANKONLY"),  # the isolated portrait
    ("shot", "tankonly"),
    ("others", False),
    ("bodyon",),                            # shell on, bay lit, tank measured
    ("tankbody", 0),
    ("shot", "tankbodyA"),
    ("tankbody", 1),
    ("shot", "tankbodyB"),
    ("tankbody", 2),
    ("shot", "tankbodyC"),
    ("tankbody", 3),
    ("shot", "tankbodyD"),
    ("tankbody", 4),
    ("shot", "tankbodyE"),                   # mirrored: the right pad's junction with the sill
    ("fov", 90),                            # zooming is a viewport setting: put it back
]

DWELL = 2.0  # settle time per stage; 3 s put each half at ~65 s of play, too close to the crash
SPLIT = 13  # first stage of part 2: the tank aim, so the shots it frames stay in its session
_part = os.environ.get("UB_CAPTURE_PART", "")
if _part not in ("1", "2"):
    print("UB_CAP_FAIL UB_CAPTURE_PART=%r must be 1 or 2 (use Scripts/run_capture.sh)" % _part)
    raise SystemExit(1)
PART = int(_part)
FIRST = 1 if PART == 1 else SPLIT
LAST = SPLIT if PART == 1 else len(STAGES)

saved = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
review = saved / "Underbody/Review"
review.mkdir(parents=True, exist_ok=True)
marker = saved / "Underbody/variant.txt"
target_idx = int(marker.read_text().strip()) if marker.exists() else 1

level = u.get_editor_subsystem(u.LevelEditorSubsystem)
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
editor_actors = u.get_editor_subsystem(u.EditorActorSubsystem)
carbp = u.load_asset("/Game/InspectionStation/Blueprints/BP_InspectableCar")
level.load_level("/Game/InspectionStation/Maps/Lvl_Garage")

CAP = u.Name("UnderbodyCam")
camera = editor_actors.spawn_actor_from_class(u.SceneCapture2D, u.Vector(450, 460, 100))
camera.tags = [CAP]

# A small lamp under the tank bay, in the editor level so it is in the world when play starts. The
# car is always raised to (450, 460, 205), which puts the bay at about (427, 510, 206); without this
# light the pit is unlit and the tank only reads as a silhouette. Scene only, never saved.
LAMP_AT = u.Vector(330, 615, 150)
LAMP_TAG = u.Name("UnderbodyLamp")
try:
    lamp = editor_actors.spawn_actor_from_class(u.PointLight, LAMP_AT)
    lamp.tags = [LAMP_TAG]  # how the body-on step finds it in the play world, and only it
    lamp_comp = lamp.get_component_by_class(u.PointLightComponent)
    lamp_comp.set_mobility(u.ComponentMobility.MOVABLE)
    if hasattr(u, "LightUnits"):
        lamp_comp.set_editor_property("intensity_units", u.LightUnits.LUMENS)
    # A small lamp 1.3 m out from the bay: 1400 lm at half a metre blew the frame out white, and
    # closer in it flattened the tank to a featureless slab instead of grazing it.
    lamp_comp.set_editor_property("intensity", 520.0)
    lamp_comp.set_editor_property("attenuation_radius", 450.0)
    lamp_comp.set_editor_property("cast_shadows", False)
    lamp_comp.set_visibility(False)  # switched on only for the body-on stages: it washes out the rest
    print("UB_CAP_LAMP %.1f,%.1f,%.1f" % (LAMP_AT.x, LAMP_AT.y, LAMP_AT.z))
except Exception as err:
    print("UB_CAP_LAMP_FAIL", repr(err)[:200])


u.EditorPythonScripting.set_keep_python_script_alive(True)
state = {"ready": False, "pressed": False, "raised_at": 0.0}
stage = 0
stamp = time.monotonic()


def crosses(part, a, b, step=1.0):
    """Does the segment a->b pass through this part's box? (slab clip, then step the real shape)"""
    lo = (part["centre"].x - part["extent"].x, part["centre"].y - part["extent"].y,
          part["centre"].z - part["extent"].z)
    hi = (part["centre"].x + part["extent"].x, part["centre"].y + part["extent"].y,
          part["centre"].z + part["extent"].z)
    d = (b.x - a.x, b.y - a.y, b.z - a.z)
    o = (a.x, a.y, a.z)
    t0, t1 = 0.0, 1.0
    for axis in range(3):
        if abs(d[axis]) < 1e-6:
            if o[axis] < lo[axis] or o[axis] > hi[axis]:
                return False
            continue
        ta, tb = (lo[axis] - o[axis]) / d[axis], (hi[axis] - o[axis]) / d[axis]
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t0 > t1:
            return False
    span = (d[0] ** 2 + d[1] ** 2 + d[2] ** 2) ** 0.5
    steps = max(2, int(span * (t1 - t0) / step))
    for i in range(steps + 1):
        t = t0 + (t1 - t0) * i / steps
        if _inside(part, u.Vector(o[0] + d[0] * t, o[1] + d[1] * t, o[2] + d[2] * t)):
            return True
    return False


def sight_of(eye, tank, parts):
    """How much of the tank a pit-floor eye can see, and which parts cut the rest.

    Probes are the tank's box corners pulled 8% in, its six face centres and its centre, in world
    space; a probe is seen when no underbody part crosses the straight line to it.
    """
    hx, hy, hz = tank["extent"].x, tank["extent"].y, tank["extent"].z
    probes = [tank["centre"] + u.Vector(hx * a * 0.92, hy * b * 0.92, hz * c * 0.92)
              for a, b, c in itertools.product((-1, 1), repeat=3)]
    probes.append(tank["centre"])
    seen, names = 0, {}
    for probe in probes:
        hit = [p["name"] for p in parts if crosses(p, eye, probe)]
        if not hit:
            seen += 1
        for name in hit:
            names[name] = names.get(name, 0) + 1
    return seen, len(probes), names


def tick(dt):
    global stage, stamp
    # DWELL lets the pose settle and the screenshot land before the next stage changes anything.
    if time.monotonic() - stamp < DWELL:
        return
    try:
        assert time.monotonic() - t0 < 340, stage
        w = ed.get_game_world()
        if not w:
            return
        car = u.GameplayStatics.get_actor_of_class(w, carbp.generated_class())
        pc = u.GameplayStatics.get_player_controller(w, 0)
        mesh = next(c for c in car.get_components_by_class(u.PoseableMeshComponent) if c.get_name() == "CarMesh")
        key = lambda k: u.get_default_object(u.SlateInspectorToolset).call_method("PressKey", (k,))

        def shutdown():
            """End play, then drop every Unreal wrapper while the engine is still up.

            Asking for the process to exit in the same tick as end_play tears the world down under a
            teardown that is still running, and freeing the wrappers during interpreter finalization
            is the shutdown crash (EXHAUST-REPAIR-REMOVAL.md): so stop ticking, ask for the end, wait
            for the world to go, drop the wrappers, and the editor exits by itself.
            """
            u.unregister_slate_post_tick_callback(cb)
            level.editor_request_end_play()
            state["quitting"] = time.monotonic()

            def release(dt):
                world_left = ed.get_game_world() is None
                waited = time.monotonic() - state["quitting"]
                if not world_left and waited < 20.0:
                    return
                print("UB_CAP_QUIT world_left=%s waited=%.1f" % (world_left, waited))
                u.unregister_slate_post_tick_callback(rel)
                state.clear()
                dropped = sum(1 for name in
                              ("camera", "lamp", "carbp", "level", "ed", "editor_actors", "mesh")
                              if globals().pop(name, None) is not None)
                print("UB_CAP_REFS dropped=%d gc=%d" % (dropped, gc.collect()))
                u.EditorPythonScripting.set_keep_python_script_alive(False)

            rel = u.register_slate_post_tick_callback(release)

        def look_from(pos, aim_at):
            # The pawn's eye sits 62 cm above its feet, so aim from there at the target.
            pawn = u.GameplayStatics.get_player_pawn(w, 0)
            pawn.set_actor_location(pos, False, True)
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(pos + u.Vector(0, 0, 62), aim_at))

        def aim(offset, look_offset):
            # Stand clear of the lift pads (y 433..488, x 397..517) and look up at the raised underside.
            origin = car.get_actor_location()
            pos = u.Vector(origin.x + offset[0], origin.y + offset[1], 98)
            look_from(pos, u.Vector(origin.x + look_offset[0], origin.y + look_offset[1],
                                    origin.z + look_offset[2]))

        def shell_visible(on):
            """The body and the dressed driver mesh it hides: no shell-off shot gets a person in it."""
            mesh.set_visibility(on, False)
            drivers = car.get_components_by_class(u.SkeletalMeshComponent)
            for comp in drivers:
                comp.set_visibility(on, False)
            return len(drivers)

        def tank_aim(fov, drop, tag):
            """Stand level with the tank's open inboard side and look across at it.

            The isolated portrait is narrower and aimed `drop` lower, which keeps the tank's skid
            plate off the bottom edge of the frame.
            """
            tank = next(c for c in car.get_components_by_class(u.StaticMeshComponent)
                        if c.get_name() == "FuelTank")
            centre = tank.get_world_transform().transform_location(u.Vector(0, 0, 0))
            origin = car.get_actor_location()
            hidden = shell_visible(False)
            u.SystemLibrary.execute_console_command(w, "fov %d" % fov)
            look_from(u.Vector(origin.x - 110, origin.y + 220, 98), centre - u.Vector(0, 0, drop))
            print("UB_CAP_%s at=%.1f,%.1f,%.1f fov=%d people_hidden=%d"
                  % (tag, centre.x, centre.y, centre.z, fov, hidden))


        def view_fov(w):
            """The fov the viewport is really rendering with, read back rather than remembered."""
            return float(u.GameplayStatics.get_player_camera_manager(w, 0).get_fov_angle())

        def hits_along(start, end):
            """Every blocking hit along a sight line, nearest first, each with its component.

            A single nearest hit is not enough: the car's hull collider (`CollisionBox`) is the
            outermost thing on the car, so it answers for every part inside it. The multi trace
            reports the whole line, which is the only way to name what is really in the way.
            """
            found = []
            for kind in (u.ObjectTypeQuery.ECC_WORLD_STATIC, u.ObjectTypeQuery.ECC_WORLD_DYNAMIC):
                got = u.SystemLibrary.line_trace_multi_for_objects(
                    w, start, end, [kind], True, [], u.DrawDebugTrace.NONE, True)
                for hit in got or []:  # the binding answers None for a line that hits nothing
                    values = hit.to_tuple()
                    if values[0]:
                        found.append((values[3],) + hit_parts(values) + (values[4],))
            return sorted(found, key=lambda h: h[0])

        def hit_parts(values):
            """Actor and component out of a hit result tuple.

            The struct has no attribute access in this build and its tuple order is not worth relying
            on, so each field is picked by type: the Actor, and the PrimitiveComponent that was
            actually struck.
            """
            def first(kind):
                return next((v for v in values if isinstance(v, kind)), None)

            return first(u.Actor), first(u.PrimitiveComponent)

        def subject_shape(kind):
            """Union box of what a frame is about: the tank group, or every underbody part."""
            if kind == "tank":
                comps = [c for c in car.get_components_by_class(u.StaticMeshComponent)
                         if c.get_name().startswith(TANK)]
            else:
                comps = list(parts_under(car).values())
            boxes = [_shape(c) for c in comps]
            lo = u.Vector(min(b["centre"].x - b["extent"].x for b in boxes),
                          min(b["centre"].y - b["extent"].y for b in boxes),
                          min(b["centre"].z - b["extent"].z for b in boxes))
            hi = u.Vector(max(b["centre"].x + b["extent"].x for b in boxes),
                          max(b["centre"].y + b["extent"].y for b in boxes),
                          max(b["centre"].z + b["extent"].z for b in boxes))
            return {"centre": (lo + hi) * 0.5, "extent": (hi - lo) * 0.5}

        def frame_measure(tag, subject, min_fill, shell_off, alone, size):
            """Fill, edge clearance and blockers of the frame just taken, from the camera that took it.

            `fill` is the subject box's angular width and height as a fraction of the frame, `edge`
            the clear frame under it, and `blocked` anything in front: level geometry a sight line
            stops on before reaching the subject, and — for shell-off or alone frames — car parts
            that should not be in the shot.
            """
            shape = subject_shape(subject)
            # Measure from the camera that shoots the frame, not from the pawn: the pawn's own view
            # trails the control rotation it is given, which once put a tank corner behind the eye.
            cm = u.GameplayStatics.get_player_camera_manager(w, 0)
            eye = cm.get_camera_location()
            rot = cm.get_camera_rotation()
            fwd = u.MathLibrary.get_forward_vector(rot)
            up = u.MathLibrary.get_up_vector(rot)
            right = u.MathLibrary.get_right_vector(rot)
            fov = view_fov(w)
            half_h = math.radians(fov) / 2
            half_v = math.atan(math.tan(half_h) * size.y / size.x)
            us, vs, hits = [], [], {}
            for index, (sx, sy, sz) in enumerate(itertools.product((-1, 1), repeat=3)):
                corner = shape["centre"] + u.Vector(shape["extent"].x * sx, shape["extent"].y * sy,
                                                    shape["extent"].z * sz)
                d = corner - eye
                us.append(math.atan2(d.dot(right), d.dot(fwd)))
                vs.append(math.atan2(d.dot(up), d.dot(fwd)))
                probe = shape["centre"] + (corner - shape["centre"]) * 0.9
                offset = probe - eye
                reach = math.sqrt(offset.x ** 2 + offset.y ** 2 + offset.z ** 2)
                blockers_here = set()
                for dist, actor, comp, where in hits_along(eye, probe):
                    if dist >= reach - 5.0 or actor is None:
                        break
                    if actor == car:
                        # The car answers traces with its hull (`CollisionBox`), the only thing on it
                        # with collision: it stands for everything inside it, so it names no part
                        # and is never counted. Look past it along the line instead.
                        continue
                    blockers_here.add(actor.get_name())  # level geometry, the lift
                    print("UB_HIT %s probe=%d corner=%s actor=%s label=%s hit_at=%.1f,%.1f,%.1f"
                          " drawn=%s dist=%.1f"
                          % (tag, index, (sx, sy, sz), actor.get_name(), actor.get_actor_label(),
                             where.x, where.y, where.z,
                             comp.is_visible() if comp is not None else None, dist))
                    break
                for name in blockers_here:
                    hits[name] = hits.get(name, 0) + 1
            fill_w = (max(us) - min(us)) / (2 * half_h)
            fill_h = (max(vs) - min(vs)) / (2 * half_v)
            edge = (min(vs) + half_v) / (2 * half_v)
            blockers = ["%s:%d" % (name, hits[name]) for name in sorted(hits)]
            if shell_off:  # the shell and the driver mesh it hides belong to no shell-off frame
                blockers += [c.get_name() for c in car.get_components_by_class(u.SkeletalMeshComponent)
                             if c.is_visible()]
                if mesh.is_visible():
                    blockers.append(mesh.get_name())
            if alone:  # nothing from the underbody may show but the tank
                blockers += [c.get_name() for c in car.get_components_by_class(u.StaticMeshComponent)
                             if c.is_visible() and c.get_name().startswith(PREFIXES)
                             and not c.get_name().startswith(TANK)]
            print("UB_FRAME %s fill=%.2f/%.2f edge=%.2f fov=%.1f blocked=%s"
                  % (tag, fill_w, fill_h, edge, fov, ",".join(blockers) or "none"))
            assert (fill_w >= min_fill and fill_h >= min_fill and edge >= FRAME_EDGE_MIN
                    and not blockers), ("framing", tag, round(fill_w, 2), round(fill_h, 2),
                                        round(edge, 2), blockers)

        def other_underbody():
            """Every underbody part except the tank, its skid, straps and filler neck."""
            return [c for c in car.get_components_by_class(u.StaticMeshComponent)
                    if c.get_name().startswith(PREFIXES) and not c.get_name().startswith(TANK)]

        def set_hidden(parts, hidden):
            # propagate=False: the parts are children of CarMesh and must stay as asked.
            for comp in parts:
                comp.set_visibility(not hidden, False)
            shell_visible(not hidden)
            print("UB_CAP_TANK_ISOLATED", "hidden" if hidden else "shown", len(parts))

        def shot(name):
            # Read the viewport before the Shot command: taking a shot reconfigures the Slate window,
            # and a size read in the same tick came back with the wrong aspect (fill_h 19.99 once).
            size = u.WidgetLayoutLibrary.get_viewport_size(w)
            u.SystemLibrary.execute_console_command(
                w, "Shot filename=" + str(review / ("var%d-%s" % (target_idx, name))).replace(chr(92), "/"))
            print("UB_CAP", name)
            if name in MEASURED:
                frame_measure(name, *MEASURED[name], size)

        def bodyon_setup():
            """Set the body-on tank shots up: shell on, lamp lit, and the bay measured."""
            shell_visible(True)  # the tank portraits hid them
            # Only the capture lamp: the level's own point lights are left exactly as they are.
            lamps = u.GameplayStatics.get_all_actors_with_tag(w, LAMP_TAG)
            for actor in lamps:
                actor.get_component_by_class(u.PointLightComponent).set_visibility(True, False)
            print("UB_CAP_LAMP_ON %d" % len(lamps))
            state["tank"] = _shape(next(c for c in car.get_components_by_class(u.StaticMeshComponent)
                                        if c.get_name() == "FuelTank"))
            state["parts"] = [_shape(c) for n, c in sorted(parts_under(car).items())
                              if not n.startswith(TANK)]

        def tankbody_pose(index):
            dx, dy, fov, drop = BODYON_EYES[index]
            origin = car.get_actor_location()
            eye = u.Vector(origin.x + dx, origin.y + dy, 160.0)
            seen, total, names = sight_of(eye, state["tank"], state["parts"])
            top = sorted(names.items(), key=lambda kv: -kv[1])[:5]
            print("UB_SIGHT_CAND %s seen=%d/%d blocks=%s"
                  % (BODYON_NAMES[index], seen, total, ".".join("%s:%d" % kv for kv in top) or "none"))
            aim((dx, dy, 0), (TANK_AIM[0], TANK_AIM[1], TANK_AIM[2] - drop))
            u.SystemLibrary.execute_console_command(w, "fov %d" % fov)


        if stage == 0:  # not staged yet: menus, variant reset, the G press
            if not state["ready"]:
                for name in ("WBP_MainMenu", "WBP_ShiftBrief"):
                    cls = u.load_class(None, "/Game/InspectionStation/UI/" + name + "." + name + "_C")
                    for widget in u.WidgetLibrary.get_all_widgets_of_class(w, cls, False):
                        widget.remove_from_parent()
                u.GameplayStatics.set_game_paused(w, False)
                u.WidgetLibrary.set_input_mode_game_only(pc)
                u.WidgetLibrary.set_focus_to_game_viewport()
                state["ready"] = True
            for _ in range(700):
                if car.get_editor_property("VariantIdx") == target_idx and car.get_editor_property("LaneX") == 450:
                    break
                car.call_method("ResetCar", ())
            else:
                raise AssertionError(("variant never generated", target_idx, car.get_editor_property("VariantIdx")))
            if abs(car.get_actor_location().y - 460) > 15:
                return  # rolling in
            if not state["pressed"]:
                u.GameplayStatics.get_player_pawn(w, 0).set_actor_location(u.Vector(505, 505, 98), False, True)
                key("G")
                state["pressed"] = True
                state["raised_at"] = time.monotonic()
                print("UB_CAP_LIFT_PRESSED", target_idx)
                return
            if car.get_actor_location().z > 200:
                stage = FIRST
            else:
                assert time.monotonic() - state["raised_at"] < 45, ("lift never raised", car.get_actor_location())
            stamp = time.monotonic()
            return

        if stage >= LAST:
            print("UB_CAP_DONE", target_idx, "part=%d" % PART,
                  "elapsed=%.1f" % (time.monotonic() - t0))
            shutdown()
            return

        step = STAGES[stage]
        op, args = step[0], step[1:]
        if op == "aim":
            if stage == FIRST:
                print("UB_CAP_RAISED", car.get_actor_location(),
                      mesh.get_editor_property("skeletal_mesh").get_name())
            aim(*args)
        elif op == "shot":
            shot(args[0])
        elif op == "shell":
            shell_visible(args[0])  # the driver mesh would stand in front of the shell-off chassis
        elif op == "tank":
            tank_aim(*args)
        elif op == "others":
            set_hidden(other_underbody(), args[0])
        elif op == "bodyon":
            bodyon_setup()
        elif op == "tankbody":
            tankbody_pose(args[0])
        elif op == "fov":
            u.SystemLibrary.execute_console_command(w, "fov %d" % args[0])
        stage += 1
        stamp = time.monotonic()
    except Exception:
        print("UB_CAP_FAIL", stage, traceback.format_exc())
        shutdown()  # a failed run shuts down like a good one: no dump from the fail path


cb = u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()
t0 = time.monotonic()  # the done marker reports this play session, which the split keeps short
