"""Trim the bay lift's pad plates back to the sill line: the left pair, and the right pair mirrored.

Each of the four pads is its own level actor with its own mesh (`SM_CarLift_lift_006`..`_009`), so one
pad can be shortened without touching an arm: verified by `Scripts/InspectLiftPads.py`, which also
shows every pad is a 59.4 x 20.6 x 14.2 cm plate under a single transform (loc 153,269,0, yaw 90,
scale 0.5) with the geometry baked into the mesh.

World x runs along the car's width and the mesh's Y maps to it (`world_x = loc.x - scale.y *
mesh_y`), so shortening is a scale on Y plus a shift in x. The left plates reached to x 406.7 — 8.7 cm
inboard of the pan's edge at 398, beside the fuel tank bay — and the right plates started at 507,
the same distance clear of the right sill at 502. Both pairs now end on their sill line and are the
same length as each other (50.7 cm), so the lift reads symmetric.

Every value is derived from the measured geometry rather than assumed, and each pad is left alone if
it is already where it should be, so re-running this changes nothing.
"""
import unreal as u

PAD_LENGTH = 50.7  # the left pair after its first trim: 398.0 - 347.3
# label -> the x its inner edge must sit on (the sill line under that side of the car)
PADS = {
    "CarLift_lift_006": 398.0,
    "CarLift_lift_007": 398.0,
    "CarLift_lift_008": 502.0,
    "CarLift_lift_009": 502.0,
}

level = u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
actors = {a.get_actor_label(): a for a in
          u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}

changed = 0
for label, inner_target in sorted(PADS.items()):
    arm = actors[label]
    comp = arm.static_mesh_component
    xf = comp.get_world_transform()
    loc, sy = xf.translation, xf.scale3d.y
    rot = xf.rotation.rotator()
    mesh = comp.static_mesh
    bounds = mesh.get_bounds()
    y_min = bounds.origin.y - bounds.box_extent.y
    y_max = bounds.origin.y + bounds.box_extent.y
    assert abs(rot.yaw - 90) < 0.01 and abs(rot.pitch) < 0.01, ('pad rotation', label, rot)
    # 0.5 as built, 0.4263 once trimmed by this script: anything else means the axis mapping below
    # no longer describes the pad, so stop rather than scale the wrong way.
    assert 0.42 < sy < 0.51, ('pad scale', label, sy)
    # Larger mesh_y is the smaller world x, so the inner end is y_min on the left, y_max on the right.
    left = inner_target < 450.0
    y_inner, y_outer = (y_min, y_max) if left else (y_max, y_min)
    x_in, x_out = loc.x - sy * y_inner, loc.x - sy * y_outer
    print('PAD_TRIM %s before x=%.1f..%.1f sy=%.4f' % (label, min(x_in, x_out),
                                                       max(x_in, x_out), sy))
    if abs(x_in - inner_target) < 0.2:
        print('PAD_TRIM %s already on %.1f' % (label, inner_target))
        continue
    new_sy = PAD_LENGTH / (y_max - y_min)
    new_x = inner_target + new_sy * y_inner
    comp.set_editor_property('relative_scale3d', u.Vector(xf.scale3d.x, new_sy, xf.scale3d.z))
    arm.set_actor_location(u.Vector(new_x, loc.y, loc.z), False, False)
    after = arm.get_actor_bounds(False)
    lo, hi = after[0].x - after[1].x, after[0].x + after[1].x
    top = after[0].z + after[1].z
    print('PAD_TRIM %s after x=%.1f..%.1f sy=%.4f top=%.1f' % (label, lo, hi, new_sy, top))
    edge = hi if left else lo  # inner edge is the one toward the car centre at x 450
    assert abs(edge - inner_target) < 0.3, ('inner edge off target', label, edge, inner_target)
    assert abs((hi - lo) - PAD_LENGTH) < 0.3, ('pad length', label, hi - lo)
    assert abs(top - 24.4) < 0.2, ('pad top moved', label, top)
    changed += 1

if changed:
    assert level.save_current_level(), 'could not save the level'
    print('PAD_TRIM_SAVED %d' % changed)
else:
    print('PAD_TRIM_SAVED 0 (already trimmed)')
