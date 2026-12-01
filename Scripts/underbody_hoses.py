"""Hoses, brake and fuel lines, cables and wiring for the real undersides (BuildRealUnderbody.py).

A route is a few points in car space. It is smoothed, pushed clear of every surface it would cut through,
and swept into a round tube; loom is corrugated, and long runs get clips.
"""
import math
import unreal as u

SPACE = u.GeometryScript_MeshSpatial
RUBBER, STEEL = "hose", "line"
SIDES = (-1, 1)


def both(kind, radius, *points):
    """The same route on the left and the right."""
    return [(kind, radius, [(x, s * y, z) for x, y, z in points]) for s in SIDES]


def lines(y, spread, *points):
    """Two brake lines and a fuel line side by side, as they are clipped to a floor or a rail."""
    return [("line", r, [(x, py + y + i * spread, z) for x, py, z in points])
            for i, r in enumerate((0.3, 0.3, 0.5))]


# Car space as in BuildRealUnderbody.py. Kinds: hose (rubber), line (steel pipe), cable (rubber, thin), loom
# (corrugated). "clip" marks a run held by clips.
ROUTES = {
    "SUV01": (
        # wiring down the inside of the right-hand rail, and the lines down the outside of the left-hand one
        [("loom clip", 1.3, [(-100, 35, 49), (-60, 36, 46), (-20, 36, 43), (30, 36, 43), (70, 35, 44), (100, 30, 48),
                             (118, 24, 56)]),
         ("cable", 0.35, [(-96, 33.5, 50), (-50, 34, 45), (10, 34.2, 44), (60, 33.5, 44), (92, 29, 48)])]
        + lines(-49, -1.5, (-84, 0, 48), (-50, 0, 44), (-10, 0, 43), (40, 0, 43), (76, 2, 44), (100, 12, 48), (116, 18, 55))
        # brake hoses at the wheels, and the pipe along the axle that feeds the rear pair
        + both("hose", 0.65, (126, 33, 47), (131, 40, 37), (138, 47, 33), (143, 50, 39))
        + both("hose", 0.65, (-110, 36, 53), (-114, 39, 43), (-121, 43, 38), (-128, 46, 40))
        + both("line", 0.3, (-126, 5, 45), (-126.5, 20, 43.5), (-127, 46, 42))
        # diff breather, fuel filler and its vent, gearbox cooler pipes, heater hose, sensor wires
        + [("hose", 0.6, [(-131, 5, 50), (-122, 12, 53), (-112, 24, 54), (-104, 30, 54.5)]),
           ("hose", 2.2, [(-97, -30, 44), (-104, -36, 43), (-110, -42, 47), (-114, -47, 54)]),
           ("hose", 0.8, [(-97, -24, 47), (-106, -30, 48), (-114, -38, 51), (-118, -44, 54)]),
           ("line", 0.5, [(84, 9, 47), (104, 12, 48), (126, 14, 47), (140, 20, 46), (164, 24, 45)]),
           ("line", 0.5, [(84, 11, 47), (104, 14, 48.5), (126, 16, 48), (140, 22, 47), (164, 26, 46)]),
           ("hose", 1.5, [(118, -24, 60), (128, -22, 50), (150, -24, 46), (163, -22, 48)]),
           ("cable", 0.3, [(88, 25, 41), (84, 30, 38), (74, 33, 40), (68, 35, 43)]),
           ("cable", 0.3, [(26, 24, 40), (34, 30, 38), (42, 34, 41)])]),
    "SUV02": (
        # wiring across the right-hand floor, lines across the left
        [("loom clip", 1.2, [(-88, 42, 32), (-50, 42, 31), (0, 42, 28), (44, 41, 30), (84, 40, 31), (104, 34, 34),
                             (118, 27, 46)]),
         ("cable", 0.35, [(-84, 44.6, 33), (-40, 44.4, 31), (20, 44.4, 30), (46, 43, 31), (90, 41, 32)])]
        + lines(-40, -1.5, (-100, -1, 46), (-92, 0, 38), (-84, 0, 32), (-40, 0, 29), (0, 0, 28), (44, 0, 30), (86, 1, 31),
                (106, 8, 36), (118, 13, 46))
        # handbrake cables, out of the tunnel and up over the axle
        + both("cable", 0.5, (-24, 15, 31), (-36, 30, 30), (-46, 41, 31), (-72, 45, 33), (-88, 45, 40), (-93, 45, 48))
        + both("hose", 0.65, (136, 36, 46), (142, 43, 35), (149, 50, 31), (155, 54, 37))
        + both("hose", 0.65, (-152, 43, 47), (-148, 46, 38), (-142, 49, 33), (-135, 49, 36))
        + both("line", 0.3, (-124.5, 8, 41), (-124, 24, 40), (-124.5, 46, 39))
        # sensor wires at the cats, tank filler and vent, diff breather
        + both("cable", 0.3, (74, 31, 25), (82, 36, 24), (92, 37, 28), (98, 36, 32))
        + [("hose", 2.2, [(-166, -36, 40), (-158, -41, 38), (-151, -45, 43), (-147, -47, 51)]),
           ("hose", 0.8, [(-166, -30, 42), (-156, -36, 42), (-148, -41, 47), (-144, -43, 52)]),
           ("hose", 0.6, [(-131, 4, 44), (-140, 8, 47), (-150, 14, 49), (-158, 18, 50)])]),
}


def smooth(points, step):
    """Catmull-Rom through the points, resampled about every `step` cm."""
    out = []
    pts = [points[0]] + list(points) + [points[-1]]
    for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:]):
        n = max(2, int(math.dist(b, c) / step))
        for i in range(n):
            t = i / n
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                    + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in range(3)))
    return out + [tuple(points[-1])]


def nearest(bvh, point):
    q = SPACE.find_nearest_point_on_mesh(bvh[0], bvh[1], u.Vector(*point),
                                         u.GeometryScriptSpatialQueryOptions())[1].position
    return q.x, q.y, q.z


def clear_of(points, radius, bvh):
    """Push a route out of whatever it cuts through, then take the kinks out. The ends stay where they plug in."""
    need = radius + 0.25
    for _ in range(12):
        moved = []
        for p in points:
            off = [a - b for a, b in zip(p, nearest(bvh, p))]
            gap = math.sqrt(sum(v * v for v in off))
            # Out of a surface means down: that is the side the pit sees.
            if gap < need:
                off = off if gap > 0.05 and off[2] <= 0.0 else [0.0, 0.0, -1.0]
                size = math.sqrt(sum(v * v for v in off))
                p = tuple(a + v / size * (need - gap + 0.1) for a, v in zip(p, off))
            moved.append(p)
        points = moved[:1] + [tuple((a[k] + 2 * b[k] + c[k]) / 4 for k in range(3))
                              for a, b, c in zip(moved, moved[1:], moved[2:])] + moved[-1:]
    return points


def tube(points, radius, sides=10, corrugated=False):
    """Vertex buffers of a capped round tube; a corrugated one steps its radius at every ring."""
    buffers = u.GeometryScriptSimpleMeshBuffers()
    verts, normals, uvs, tris = [], [], [], []
    side = (0.0, 0.0, 1.0)
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        t = [y - x for x, y in zip(a, b)]
        size = math.sqrt(sum(v * v for v in t)) or 1.0
        t = [v / size for v in t]
        along = sum(x * y for x, y in zip(side, t))  # carry the frame along, so the tube does not twist
        n = [x - along * y for x, y in zip(side, t)]
        size = math.sqrt(sum(v * v for v in n))
        n = [v / size for v in n] if size > 1e-4 else [0.0, 1.0, 0.0]
        m = [t[1] * n[2] - t[2] * n[1], t[2] * n[0] - t[0] * n[2], t[0] * n[1] - t[1] * n[0]]
        side = tuple(n)
        r = radius * (0.86 if corrugated and i % 2 else 1.0)
        for s in range(sides):
            c, d = math.cos(2 * math.pi * s / sides), math.sin(2 * math.pi * s / sides)
            out = [c * x + d * y for x, y in zip(n, m)]
            verts.append(u.Vector(*(q + r * v for q, v in zip(p, out))))
            normals.append(u.Vector(*out))
            uvs.append(u.Vector2D(s / sides, i * 0.1))
    for i in range(len(points) - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            tris += [u.IntVector(a, b, a + sides), u.IntVector(b, b + sides, a + sides)]
    last = (len(points) - 1) * sides
    for s in range(1, sides - 1):
        tris += [u.IntVector(0, s + 1, s), u.IntVector(last, last + s, last + s + 1)]
    buffers.vertices, buffers.normals, buffers.uv0, buffers.triangles = verts, normals, uvs, tris
    return buffers


def add_hoses(name, mesh, slots):
    """Append the routes of one SUV to its underside. `slots` maps RUBBER and STEEL to material ids."""
    edits, bvh = u.GeometryScript_MeshEdits, (mesh, SPACE.build_bvh_for_mesh(mesh)[1])
    made, cut, total = u.DynamicMesh(), 0, 0
    u.GeometryScript_Materials.enable_material_i_ds(made)

    def add(points, radius, slot, **kw):
        edits.append_buffers_to_mesh(made, tube(points, radius, **kw), slots[slot])

    for kind, radius, points in ROUTES[name]:
        loom = kind.startswith("loom")
        path = clear_of(smooth(points, 2.0), radius, bvh)
        for p in path[2:-2]:
            total += 1
            cut += math.dist(p, nearest(bvh, p)) < radius * 0.6
        add(smooth(path, 0.45) if loom else path, radius, STEEL if kind.startswith("line") else RUBBER, corrugated=loom)
        if "clip" in kind:
            for i in range(6, len(path) - 6, 12):
                add(path[i:i + 2], radius + 0.3, STEEL, sides=12)
    edits.append_mesh(mesh, made, u.Transform())
    print("RU_HOSES %s routes=%d tris=%d cutting=%d/%d" % (name, len(ROUTES[name]), made.get_triangle_count(), cut, total))
    assert cut < total * 0.04, (name, "hoses cut through parts", cut, total)
