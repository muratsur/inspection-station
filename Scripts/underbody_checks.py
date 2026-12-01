"""The two underbody measurements, in one place.

MeasureUnderbodyClipping.py compares every part with the car shell; CheckUnderbodyOverlaps.py
compares the parts with each other. Neither can see what the other does, so a part move has to be
signed off by both: verify() runs them in one pass and prints a single verdict, and
BuildCarUnderbody.py calls it at the end of every rebuild.

Both halves read the parts off the InspectableCar actor in the loaded level, i.e. the components
the blueprint actually built, not the asset's defaults.
"""
import itertools
from pathlib import Path
import unreal as u

VEHICLES = "/Game/Tire_Repair_Shop/Meshes/Vehicles"
VARIANTS = [(1, "SK_SUV01_Rigged", "SM_SUV01_Main"), (2, "SK_SUV02_Rigged", "SM_SUV02_Main")]
GARAGE = "/Game/InspectionStation/Maps/Lvl_Garage"
GROUP = "UnderbodyDetail"  # the chassis is what hangs under this; a name alone does not make a part ours
PREFIXES = ("FrameRail", "RailFlange", "CrossMember", "CrossGusset", "FloorPan", "FloorRib",
            "TransmissionTunnel", "SeatTub", "FuelTank", "TankStrap", "FillerNeck", "DriveShaft",
            "DiffHousing", "DiffCover", "RearAxle", "HalfShaft", "TrailingArm", "SpringSeat",
            "FrontSubframe", "LowerArm", "Strut", "TieRod", "SteeringRack", "SwayBar", "BrakeLine",
            "FuelLine", "HeatShield", "JackPoint", "JackPad", "UnderbodyBolt", "CoilSpring",
            "ShockAbsorber", "Panhard", "BrakeDisc", "RearBrakeDisc", "BrakeCaliper",
            "Exhaust", "Catalytic", "Muffler", "Resonator", "Charcoal", "CentreBearing")
GRID = 2.0          # overlap sample spacing in cm
MAX_SAMPLES = 60000
GROWTH = 1.25       # an existing overlap may grow to this multiple of its baseline volume
BASELINE = Path(__file__).with_name("underbody_overlap_baseline.txt")
DEBUG_SHELL = False  # log every shell column for a few parts

log = lambda m: u.log("UB_CLIP " + str(m))
xlog = lambda m: u.log("UB_XING " + str(m))


def car_actor():
    for actor in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
        if actor.get_actor_label() == "InspectableCar":
            return actor
    raise AssertionError("InspectableCar not in level")


def ensure_garage_level():
    """Load the garage map unless it is already the level being edited."""
    level = u.get_editor_subsystem(u.LevelEditorSubsystem)
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    name = str(u.GameplayStatics.get_current_level_name(world)) if world else ""
    if "Lvl_Garage" not in name:
        level.load_level(GARAGE)
    return level


def parts_under(car):
    parts = {comp.get_name(): comp for comp in car.get_components_by_class(u.StaticMeshComponent)
             if comp.get_name().startswith(PREFIXES) and comp.get_attach_parent().get_name() == GROUP
             and comp.get_editor_property("static_mesh")}  # geometry-free leftovers are graph anchors, not parts
    # Every measurement below takes the component location as the centre of the geometry.
    off = sorted(n for n, c in parts.items() if c.static_mesh.get_bounds().origin.length() > 0.1)
    assert not off, "off-centre mesh pivot, boxes would be wrong: %s" % off
    return parts


def mesh_from_asset(asset):
    """Copy an asset's render geometry into a DynamicMesh (skeletal if the API exists)."""
    out = u.DynamicMesh()
    opts = u.GeometryScriptCopyMeshFromAssetOptions()
    lod = u.GeometryScriptMeshReadLOD()
    if asset.get_class().get_name().startswith("SkeletalMesh") and hasattr(
            u.GeometryScript_AssetUtils, "copy_mesh_from_skeletal_mesh"):
        u.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(asset, out, opts, lod)
        return out, "skeletal"
    u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(asset, out, opts, lod)
    return out, "static"


def shell_hits(spatial, bvh, x, y):
    """Every shell surface in the vertical column at (x, y), top-down.

    A miss comes back as a (0, 0, 0) hit, so each hit is validated against the ray.
    """
    hits = []
    start = 320.0
    for _ in range(14):
        hit = spatial.find_nearest_ray_intersection_with_mesh(
            bvh[0], bvh[1], u.Vector(x, y, start), u.Vector(0, 0, -1),
            u.GeometryScriptSpatialQueryOptions())[1]
        p = hit.hit_position
        if abs(p.x - x) > 0.5 or abs(p.y - y) > 0.5 or p.z >= start - 0.01 or p.z < -1.0:
            break
        hits.append(p.z)
        start = p.z - 0.5
    return hits


def shell_clipping(car):
    """Ray columns down through each shell, part by part. Returns {variant: (clipped, clear, no_shell)}."""
    mesh_comp = next(c for c in car.get_components_by_class(u.PoseableMeshComponent)
                     if c.get_name() == "CarMesh")
    mesh_inv = mesh_comp.get_world_transform().inverse_transform_location
    parts = parts_under(car)
    log("parts=%d" % len(parts))

    spatial = u.GeometryScript_MeshSpatial
    summary = {}
    for idx, sk_name, sm_name in VARIANTS:
        sk = u.load_asset("%s/%s.%s" % (VEHICLES, sk_name, sk_name))
        sm = u.load_asset("%s/%s.%s" % (VEHICLES, sm_name, sm_name))
        assert sk and sm, (sk_name, sm_name)
        sb, mb = sk.get_bounds(), sm.get_bounds()
        log("bounds %s sk_origin=%s sk_extent=%s sm_origin=%s sm_extent=%s"
            % (idx, sb.origin, sb.box_extent, mb.origin, mb.box_extent))
        dyn, mode = mesh_from_asset(sk)
        built = spatial.build_bvh_for_mesh(dyn)
        bvh = (dyn, built[1])
        log("mesh %d source=%s triangles=%s" % (idx, mode, getattr(built[1], "tri_count", "?")))

        clipped, clear, open_sky = [], [], []
        rows = []
        for name, comp in sorted(parts.items()):
            t = comp.get_world_transform()
            b = comp.static_mesh.get_bounds()
            ex, ey, ez = b.box_extent.x, b.box_extent.y, b.box_extent.z
            asset_corners = [mesh_inv(t.transform_location(u.Vector(ex * sx, ey * sy, ez * sz)))
                             for sx, sy, sz in itertools.product((-1.0, 1.0), repeat=3)]
            top = max(c.z for c in asset_corners)
            bottom = min(c.z for c in asset_corners)
            samples = [(c.x, c.y) for c in asset_corners]
            centre = mesh_inv(t.transform_location(u.Vector(0, 0, 0)))
            samples.append((centre.x, centre.y))
            lowest = None
            debug = DEBUG_SHELL and name in ("JackPad0", "CrossMember0", "CrossGussetA0", "FloorPan")
            for x, y in samples:
                # hits run top-down, so the last one still above the part is the lowest surface above it
                column = shell_hits(spatial, bvh, x, y)
                above = [z for z in column if z > bottom + 0.1]
                if debug:
                    log("v%d %s sample=(%.1f, %.1f) bottom=%.1f column=%s"
                        % (idx, name, x, y, bottom, [round(z, 1) for z in column]))
                if above:
                    lowest = above[-1] if lowest is None else min(lowest, above[-1])
            if lowest is None:
                open_sky.append(name)
                rows.append((name, top, None, None))
                continue
            gap = lowest - top
            rows.append((name, top, lowest, gap))
            if gap >= 0.5:
                clear.append((name, round(gap, 2)))
            else:
                clipped.append((name, round(gap, 2)))
        summary[idx] = (clipped, clear, open_sky)
        for name, top, lowest, gap in rows:
            log("v%d %-20s top=%8.2f shell_low=%s gap=%s" % (
                idx, name, top,
                "none" if lowest is None else "%8.2f" % lowest,
                "none" if gap is None else "%8.2f" % gap))
        log("v%d CLIPPED=%d %s" % (idx, len(clipped), clipped))
        log("v%d CLEAR=%d" % (idx, len(clear)))
        log("v%d NO_SHELL=%d %s" % (idx, len(open_sky), open_sky))

    for idx in summary:
        clipped, clear, open_sky = summary[idx]
        log("v%d TOTAL clipped=%d clear=%d no_shell=%d"
            % (idx, len(clipped), len(clear), len(open_sky)))
    return summary


def _shape(comp):
    """World AABB plus the local half extents and inverse transform of one part."""
    mesh = comp.static_mesh
    t = comp.get_world_transform()
    b = mesh.get_bounds()
    hx, hy, hz = b.box_extent.x, b.box_extent.y, b.box_extent.z
    corners = [t.transform_location(u.Vector(hx * sx, hy * sy, hz * sz))
               for sx, sy, sz in itertools.product((-1.0, 1.0), repeat=3)]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    lo = u.Vector(min(xs), min(ys), min(zs))
    hi = u.Vector(max(xs), max(ys), max(zs))
    return {"name": comp.get_name(), "inv": t.inverse_transform_location,
            # A cylinder's axis is its local Z; its radius is the local X/Y half extent.
            "cylinder": "Cylinder" in mesh.get_name(),
            "half": (hx, hy, hz), "centre": (hi + lo) * 0.5, "extent": (hi - lo) * 0.5}


def _inside(part, point):
    """Is a world point inside this part's actual (analytic) shape?"""
    p = part["inv"](point)
    hx, hy, hz = part["half"]
    if abs(p.x) > hx or abs(p.y) > hy or abs(p.z) > hz:
        return False
    if part["cylinder"]:
        return p.x * p.x + p.y * p.y <= hx * hx
    return True


def part_overlaps(car):
    """Sample every pair's shared world volume. Returns [{pair, volume, hits, size}]."""
    parts = [_shape(comp) for comp in parts_under(car).values()]
    xlog("parts=%d" % len(parts))

    found = []
    for a, b in itertools.combinations(parts, 2):
        lo = u.Vector(max(a["centre"].x - a["extent"].x, b["centre"].x - b["extent"].x),
                      max(a["centre"].y - a["extent"].y, b["centre"].y - b["extent"].y),
                      max(a["centre"].z - a["extent"].z, b["centre"].z - b["extent"].z))
        hi = u.Vector(min(a["centre"].x + a["extent"].x, b["centre"].x + b["extent"].x),
                      min(a["centre"].y + a["extent"].y, b["centre"].y + b["extent"].y),
                      min(a["centre"].z + a["extent"].z, b["centre"].z + b["extent"].z))
        if lo.x > hi.x or lo.y > hi.y or lo.z > hi.z:
            continue
        step = GRID
        while ((hi.x - lo.x) / step + 1) * ((hi.y - lo.y) / step + 1) * ((hi.z - lo.z) / step + 1) > MAX_SAMPLES:
            step *= 2.0
        hits = 0
        span = [lo.x, lo.y, lo.z, hi.x, hi.y, hi.z]
        x = lo.x + step * 0.5
        while x < hi.x:
            y = lo.y + step * 0.5
            while y < hi.y:
                z = lo.z + step * 0.5
                while z < hi.z:
                    p = u.Vector(x, y, z)
                    if _inside(a, p) and _inside(b, p):
                        hits += 1
                        span = [min(span[0], x), min(span[1], y), min(span[2], z),
                                max(span[3], x), max(span[4], y), max(span[5], z)]
                    z += step
                y += step
            x += step
        if hits:
            size = (span[3] - span[0] + step, span[4] - span[1] + step, span[5] - span[2] + step)
            pair = "%s|%s" % (a["name"], b["name"])
            found.append({"pair": pair, "hits": hits, "step": step,
                          "volume": int(round(hits * step ** 3)), "size": size})
            xlog("%s samples=%d step=%.0f overlap=%.0fx%.0fx%.0f"
                 % (pair, hits, step, size[0], size[1], size[2]))

    xlog("TOTAL overlapping_pairs=%d" % len(found))
    return found


def read_baseline():
    """{pair: volume} of the overlaps already accepted, and whether that file exists at all."""
    if not BASELINE.exists():
        return {}, False
    known = {}
    for line in BASELINE.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        name, volume = line.rsplit(None, 1)
        known[name] = int(volume)
    return known, True


def write_baseline(found):
    """The one accepted-overlap record for the underbody; rewritten only for an accepted layout."""
    lines = [
        "# The accepted interpenetration record for the car underbody: every part pair that already",
        "# overlaps in the layout that passed the shell test on both variants, with its sampled",
        "# overlap volume in cm3 (2 cm grid, 8 cm3 a sample). VerifyUnderbody.py fails on a pair that",
        "# is not listed here, or one that grows past %.2fx its volume. The run that passes the shell"
        % GROWTH,
        "# test writes this file when it is missing (UB_VERIFY seeded); superseded baselines are not",
        "# kept as separate files.",
        "#",
        "# History, oldest first: 158 pairs for the first flat underbody, 161 after the rebuild to real",
        "# component sizes, 161 with the tank bay opened (left rail's lower web cut over the bay, tank",
        "# 1 cm lower on a thinner skid).",
        "#",
        "# Most of the list is intended: frame rails welded into cross members and gussets, straps",
        "# and bolts sunk into the parts they hold. Still to redesign, not yet fixed:",
        "# TransmissionTunnel|DriveShaft, LowerArmFront|LowerArmRear, the arms crossing FrameRail,",
        "# CrossMember3|FrontSubframe, FloorPan|HeatShield and the rear-corner",
        "# HalfShaft/TrailingArm/SpringSeat/JackPoint cluster.",
    ]
    for item in sorted(found, key=lambda o: o["pair"]):
        lines.append("%s %d" % (item["pair"], item["volume"]))
    BASELINE.write_text("\n".join(lines) + "\n")


def verify():
    """Both checks in one pass, compared with the accepted baseline. Prints UB_VERIFY_PASS/FAIL."""
    ensure_garage_level()
    car = car_actor()
    shell = shell_clipping(car)
    overlaps = part_overlaps(car)

    known, seeded = read_baseline()
    current = {o["pair"]: o["volume"] for o in overlaps}
    new = sorted(p for p in current if p not in known)
    grew = sorted(p for p in current if p in known and current[p] > known[p] * GROWTH + 1)
    fixed = sorted(p for p in known if p not in current)
    clipped = {idx: len(row[0]) for idx, row in shell.items()}

    u.log("UB_VERIFY shell " + " ".join("v%d_clipped=%d" % (i, n) for i, n in sorted(clipped.items())))
    u.log("UB_VERIFY parts pairs=%d known=%d new=%d grew=%d fixed=%d"
          % (len(current), len(known), len(new), len(grew), len(fixed)))
    for pair in new:
        u.log("UB_VERIFY_NEW %s volume=%d" % (pair, current[pair]))
    for pair in grew:
        u.log("UB_VERIFY_GREW %s %d->%d" % (pair, known[pair], current[pair]))
    for pair in fixed:
        u.log("UB_VERIFY_FIXED %s" % pair)
    # Seed only from a state that already clears the shell: a clipped layout is not a baseline.
    if not seeded and not sum(clipped.values()):
        write_baseline(overlaps)
        u.log("UB_VERIFY seeded baseline %s with %d pairs" % (BASELINE.name, len(current)))
        new, grew = [], []
    elif not seeded:
        u.log("UB_VERIFY no baseline and the shell is clipped: fix the clipping first")

    bad = sum(clipped.values()) + len(new) + len(grew)
    u.log("%s clipped=%d new=%d grew=%d" % ("UB_VERIFY_PASS" if not bad else "UB_VERIFY_FAIL",
                                            sum(clipped.values()), len(new), len(grew)))
    return not bad
