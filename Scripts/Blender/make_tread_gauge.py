"""Model the handheld digital tread depth gauge. Run by Scripts/BuildGaugeModel.py, or by hand:

    blender -b --factory-startup -P make_tread_gauge.py -- <output folder> [preview.png]

Four parts in one shared space, in cm: the player looks along +X, so the gauge's face is on -X; +Y is the
player's right and +Z is up, towards the tyre. Z 0 is the top of the foot, which rests across the tread.
"""
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:]
out = Path(args[0])
CM = 0.01
LOOK = {"GaugeBody": ((0.018, 0.019, 0.021), 0.55, 0.0), "GaugeShell": ((0.78, 0.42, 0.02), 0.42, 0.0),
        "GaugeRubber": ((0.012, 0.012, 0.013), 0.75, 0.0), "GaugeSteel": ((0.55, 0.55, 0.56), 0.28, 1.0),
        "GaugeLCD": ((0.36, 0.42, 0.33), 0.18, 0.0), "GaugeInk": ((0.01, 0.012, 0.01), 0.5, 0.0),
        "GaugePrint": ((0.75, 0.75, 0.72), 0.5, 0.0)}


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = next(n for n in made.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    colour, rough, metal = LOOK[name]
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    return made


def add(bm, look, bevel=0.0, segments=3):
    """Turn a bmesh (in cm) into an object with one material, its hard edges rounded."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0.0) > math.radians(28)]
        bmesh.ops.bevel(bm, geom=sharp, offset=bevel, segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True)
    for face in bm.faces:
        face.smooth = True
    mesh = bpy.data.meshes.new(look)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material(look))
    made = bpy.data.objects.new(look, mesh)
    bpy.context.scene.collection.objects.link(made)
    return made


def block(x0, x1, y0, y1, z0, z1, look, bevel=0.0, segments=3, taper=1.0):
    """A box; `taper` narrows its lower end across Y."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        low = v.co.z < 0
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0) * (taper if low else 1.0),
                       (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    return add(bm, look, bevel, segments)


def turned(profile, look, axis="Z", at=(0, 0, 0), steps=40):
    """A lathe part: (radius, height) pairs spun about an axis."""
    bm = bmesh.new()
    rings = []
    for r, h in profile:
        ring = []
        for i in range(steps):
            a = 2 * math.pi * i / steps
            p = Vector((r * math.cos(a), r * math.sin(a), h))
            ring.append(bm.verts.new(p if axis == "Z" else Vector((p.z, p.x, p.y))))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(at))
    made = add(bm, look)
    made.data.set_sharp_from_angle(angle=math.radians(32))
    return made


def outline(points, x0, x1, look, bevel, segments=4):
    """A flat (y, z) outline given thickness along X."""
    bm = bmesh.new()
    front = [bm.verts.new((x0, y, z)) for y, z in points]
    back = [bm.verts.new((x1, y, z)) for y, z in points]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(points)):
        j = (i + 1) % len(points)
        bm.faces.new((front[j], front[i], back[i], back[j]))
    return add(bm, look, bevel, segments)


def rounded(points, r, steps=7):
    """Round the corners of a (y, z) outline."""
    done = []
    for i, p in enumerate(points):
        a, p, b = Vector(points[i - 1]), Vector(p), Vector(points[(i + 1) % len(points)])
        u, v = (a - p).normalized(), (b - p).normalized()
        s, e = p + u * r, p + v * r
        for k in range(steps + 1):
            t = k / steps
            done.append(tuple((1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e))
    return done


SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
            "8": "abcdefg", "9": "abcdfg"}


def digit(lit, y, z, w, h, x):
    """The `lit` segments of a seven-segment LCD digit, lower left at (y, z), by letter."""
    t, g = w * 0.2, w * 0.05
    bars = {"a": (g + t / 2, h - t, w - g - t / 2, h), "d": (g + t / 2, 0, w - g - t / 2, t),
            "g": (g + t / 2, h / 2 - t / 2, w - g - t / 2, h / 2 + t / 2), "f": (0, h / 2 + g, t, h - t * 0.6),
            "b": (w - t, h / 2 + g, w, h - t * 0.6), "e": (0, t * 0.6, t, h / 2 - g), "c": (w - t, t * 0.6, w, h / 2 - g)}
    return {k: block(x - 0.012, x, y + a, y + c, z + b, z + d, "GaugeInk") for k, (a, b, c, d) in bars.items()
            if k in lit}


def text(words, y, z, size, x, look="GaugePrint", align="CENTER"):
    """Printed lettering on the face."""
    curve = bpy.data.curves.new("t", "FONT")
    curve.body, curve.size, curve.align_x, curve.extrude = words, size, align, 0.004
    curve.resolution_u = 2
    made = bpy.data.objects.new("t", curve)
    bpy.context.scene.collection.objects.link(made)
    # Text lies in XY facing +Z: stand it up so it reads from -X with the player's right at +Y.
    made.matrix_world = Matrix(((0, 0, -1, x), (1, 0, 0, y), (0, 1, 0, z), (0, 0, 0, 1)))
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(made.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mesh.transform(made.matrix_world)
    bpy.data.objects.remove(made)
    mesh.materials.clear()
    mesh.materials.append(material(look))
    flat = bpy.data.objects.new("t", mesh)
    bpy.context.scene.collection.objects.link(flat)
    return flat


def part(name, pieces):
    bpy.ops.object.select_all(action="DESELECT")
    for p in pieces:
        p.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    if len(pieces) > 1:
        bpy.ops.object.join()
    made = bpy.context.view_layer.objects.active
    made.name = made.data.name = name
    made.matrix_world = Matrix.Identity(4)
    return made


bpy.ops.wm.read_factory_settings(use_empty=True)
T0, T1 = -0.95, 0.95  # the body's front and back
FACE = T0 - 0.16      # the yellow face plate stands a little proud

# --- body: a charcoal case, waisted for the hand, with a yellow face plate -----------------------------
case = [(-2.15, -2.0), (2.15, -2.0), (2.15, -5.1), (1.72, -6.6), (1.72, -9.2), (1.35, -10.2), (-1.35, -10.2),
        (-1.72, -9.2), (-1.72, -6.6), (-2.15, -5.1)]
body = [outline(rounded(case, 0.42), T0, T1, "GaugeBody", 0.2)]
plate = [(-1.86, -2.3), (1.86, -2.3), (1.86, -5.0), (1.42, -6.5), (1.42, -9.0), (-1.42, -9.0), (-1.42, -6.5), (-1.86, -5.0)]
body.append(outline(rounded(plate, 0.34), FACE, T0 + 0.2, "GaugeShell", 0.06, 2))
# display: a dark bezel round the glass, with the reading on it
body.append(outline(rounded([(-1.55, -2.62), (1.55, -2.62), (1.55, -4.62), (-1.55, -4.62)], 0.18), FACE - 0.07, FACE + 0.1,
                    "GaugeBody", 0.04, 2))
GLASS = FACE - 0.085
body.append(outline(rounded([(-1.32, -2.84), (1.32, -2.84), (1.32, -4.4), (-1.32, -4.4)], 0.08), GLASS, FACE, "GaugeLCD", 0.0))
# Readings are whole millimetres, so ".00" is printed and only the first digit is live: a part per segment.
# The printed ".00" is its own part as well, so the whole reading can blink.
fixed = [bar for y in (-0.16, 0.4) for bar in digit(SEGMENTS["0"], y, -4.16, 0.42, 0.95, GLASS).values()]
fixed.append(block(GLASS - 0.012, GLASS, -0.42, -0.31, -4.16, -4.05, "GaugeInk"))
units = digit("abcdefg", -1.0, -4.16, 0.42, 0.95, GLASS)
body.append(text("mm", 1.12, -4.16, 0.3, GLASS - 0.006, "GaugeInk"))
body.append(text("TREAD DEPTH", -0.28, -3.1, 0.2, GLASS - 0.006, "GaugeInk"))
# buttons, with what they do printed under them
for y, z, words, look in ((-0.82, -5.55, "ON/OFF", "GaugeBody"), (0.82, -5.55, "ZERO", "GaugeBody"), (0.0, -6.95, "mm/in", "GaugeRubber")):
    body.append(turned([(0.0, 0.12), (0.5, 0.12), (0.5, -0.02), (0.46, -0.1), (0.3, -0.15), (0.01, -0.16)], look, "X", (FACE, y, z), 32))
    body.append(text(words, y, z - 0.82, 0.2, FACE - 0.004, "GaugeInk"))
body.append(text("0 - 25 mm", 0.0, -8.6, 0.26, FACE - 0.004, "GaugeInk"))
# ribbed rubber on both flanks, case screws, battery door, lanyard eye
for s in (-1, 1):
    body.append(block(-0.72, 0.72, min(s * 1.6, s * 1.84), max(s * 1.6, s * 1.84), -9.0, -6.75, "GaugeRubber", 0.09))
    for i in range(8):
        z = -8.8 + i * 0.27
        body.append(block(-0.78, 0.78, min(s * 1.7, s * 1.93), max(s * 1.7, s * 1.93), z, z + 0.14, "GaugeRubber", 0.04, 2))
for y, z in ((-1.75, -2.4), (1.75, -2.4), (-1.3, -9.65), (1.3, -9.65)):
    body.append(turned([(0.0, 0.0), (0.17, 0.0), (0.17, 0.05), (0.13, 0.08), (0.01, 0.08)], "GaugeSteel", "X", (T1 - 0.01, y, z), 20))
    body.append(block(T1 + 0.066, T1 + 0.074, y - 0.11, y + 0.11, z - 0.02, z + 0.02, "GaugeInk"))
body.append(outline(rounded([(-1.1, -4.4), (1.1, -4.4), (1.1, -6.6), (-1.1, -6.6)], 0.2), T1 - 0.02, T1 + 0.05, "GaugeBody", 0.03, 2))
bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.085, major_segments=28, minor_segments=10,
                                 location=(0, 0, -10.36), rotation=(math.pi / 2, 0, math.pi / 2))
eye = bpy.context.object
eye.data.transform(eye.matrix_world)
eye.matrix_world = Matrix.Identity(4)
eye.data.materials.append(material("GaugeSteel"))
for face in eye.data.polygons:
    face.use_smooth = True
body.append(eye)

# --- stem, foot and probe ------------------------------------------------------------------------------
stem = [turned([(0.0, -2.05), (0.82, -2.05), (0.82, -1.78), (0.74, -1.7), (0.5, -1.7), (0.5, -0.62), (0.0, -0.62)], "GaugeSteel")]
stem += [turned([(0.46, z), (0.545, z + 0.02), (0.545, z + 0.1), (0.46, z + 0.12)], "GaugeBody") for z in (-1.52, -1.3, -1.08)]
bar = [(-2.9, -0.04), (-2.9, -0.34), (-2.5, -0.62), (-0.95, -0.78), (0.95, -0.78), (2.5, -0.62), (2.9, -0.34), (2.9, -0.04)]
foot = [outline(rounded(bar, 0.12, 4), -0.48, 0.48, "GaugeSteel", 0.06, 2)]
foot += [block(-0.4, 0.4, min(s * 1.55, s * 2.75), max(s * 1.55, s * 2.75), -0.06, 0.0, "GaugeSteel", 0.02, 2) for s in (-1, 1)]
foot.append(turned([(0.0, -0.8), (0.62, -0.8), (0.62, 0.0), (0.3, 0.0), (0.3, -0.05), (0.0, -0.05)], "GaugeSteel"))
probe = [turned([(0.0, -0.3), (0.16, -0.3), (0.16, 0.95), (0.13, 1.02), (0.13, 1.28), (0.05, 1.4), (0.01, 1.42)], "GaugeSteel", steps=24)]

parts = [part("SM_GaugeGrip", body), part("SM_GaugeStem", stem), part("SM_GaugeFoot", foot), part("SM_GaugeProbe", probe)]
parts += [part("SM_GaugeSeg" + k.upper(), [bar]) for k, bar in sorted(units.items())] + [part("SM_GaugeDigits", fixed)]
for made in parts:
    made.data.transform(Matrix.Scale(CM, 4))
    bpy.ops.object.select_all(action="DESELECT")
    made.select_set(True)
    bpy.context.view_layer.objects.active = made
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    made.data.calc_loop_triangles()
    lo, hi = (Vector([f(v.co[i] for v in made.data.vertices) / CM for i in range(3)]) for f in (min, max))
    print("GAUGE_PART %s tris=%d x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (
        made.name, len(made.data.loop_triangles), lo.x, hi.x, lo.y, hi.y, lo.z, hi.z))
    # Blender's +Y becomes Unreal's -Y on the way through FBX: mirror it here so that right stays right.
    made.data.transform(Matrix.Scale(-1, 4, Vector((0, 1, 0))))
    made.data.flip_normals()
    bpy.ops.export_scene.fbx(filepath=str(out / (made.name + ".fbx")), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", use_tspace=True,
                             axis_forward="X", axis_up="Z", bake_space_transform=True, add_leaf_bones=False)
    made.data.transform(Matrix.Scale(-1, 4, Vector((0, 1, 0))))
    made.data.flip_normals()
print("GAUGE_DONE")

if len(args) > 1:  # a picture to look at
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 48, True
    scene.render.resolution_x, scene.render.resolution_y = 1500, 1100
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.32, 0.34, 0.37, 1)
    for at, power, size in (((-0.25, -0.2, 0.2), 4.0, 0.2), ((-0.2, 0.25, 0.05), 2.0, 0.15), ((0.2, 0.1, 0.2), 2.5, 0.2)):
        light = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"))
        light.data.energy, light.data.size = power, size
        light.location = at
        light.rotation_euler = (Vector((0, 0, -0.045)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(light)
    for i, (dy, turn) in enumerate(((-0.075, 0.0), (0.0, 38.0), (0.075, 168.0))):  # front, three-quarter, back
        for p in parts:
            copy = p.copy()
            copy.matrix_world = Matrix.Translation((0, dy, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
            scene.collection.objects.link(copy)
    for p in parts:
        p.hide_render = True
    camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    camera.data.lens = 60
    camera.location = (-0.36, 0, -0.025)
    camera.rotation_euler = (Vector((0, 0, -0.045)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.filepath = args[1]
    bpy.ops.render.render(write_still=True)
    print("GAUGE_PREVIEW")
