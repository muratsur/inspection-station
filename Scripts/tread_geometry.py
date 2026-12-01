"""The front-right tyre as it is modelled. The wheel bone sits at the tyre's inner edge, not in its middle.

BuildTreadWear.py and BuildTreadGauge.py build from the numbers; TestTreadGauge.py measures the model itself, so
it does not inherit them. Distances are in cm outboard of the wheel bone.
"""
import math

MIDDLE = 12.3  # of the tread, on both cars
RADIUS = {1: 38.67, 2: 36.47}  # by VariantIdx
SHOULDER = MIDDLE - 8.0  # middle of the inner groove


def measured(variant):
    """(inner edge, outer edge, radius) of the flat of the tread, off the body the game uses."""
    import unreal as u
    from underbody_checks import mesh_from_asset

    name = "SUV0%d" % variant
    hub = {1: (143.0, 65.1, 38.7), 2: (154.7, 68.6, 36.0)}[variant]
    body = u.load_asset("/Game/CitySampleVehicles/InspectionUnderbody/SK_%s_Open" % name)
    space, mesh = u.GeometryScript_MeshSpatial, mesh_from_asset(body)[0]
    bvh = space.build_bvh_for_mesh(mesh)[1]
    rim = {}
    for i in range(60):
        out = i * 0.5
        for degrees in range(215, 326, 5):  # the lower half: the body is above
            c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
            hit = space.find_nearest_ray_intersection_with_mesh(
                mesh, bvh, u.Vector(hub[0] + 60 * c, hub[1] + out, hub[2] + 60 * s), u.Vector(-c, 0, -s),
                u.GeometryScriptSpatialQueryOptions())[1].hit_position
            r = math.hypot(hit.x - hub[0], hit.z - hub[2])
            if abs(hit.y - hub[1] - out) < 0.2 and 25.0 < r < 45.0:
                rim[out] = max(rim.get(out, 0.0), r)
    radius = sorted(rim.values())[len(rim) // 2]  # most of the width is the flat of the tread
    flat = [out for out, r in rim.items() if abs(r - radius) < 0.1]
    return min(flat), max(flat), radius
