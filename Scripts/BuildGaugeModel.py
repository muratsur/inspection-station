"""Put the modelled tread gauge (Scripts/Blender/make_tread_gauge.py) in the inspector's hand.

Runs Blender to make the four parts, imports them, gives them their materials and fits them to the four
components BuildTreadGauge.py made on the first-person camera, in the same pose. The components keep their names,
so the functions that draw and stow the gauge are untouched.

Idempotent. Prints GAUGE_PASS.
"""
import subprocess
import tempfile
from pathlib import Path
import unreal as u

BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
PLAYER = "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter"
DIR = "/Game/InspectionStation/Tread/Gauge"
PARTS = ("GaugeGrip", "GaugeStem", "GaugeFoot", "GaugeProbe")
SEGMENTS = tuple("GaugeSeg" + k for k in "ABCDEFG") + ("GaugeDigits",)  # the reading, lit by the HUD
# The foot's top, in the camera's space; the face turned a little towards the eye, the probe tipped up at the tyre.
AT, POSE = u.Vector(27.0, 9.5, -3.2), u.Rotator(roll=-6.0, pitch=-10.0, yaw=-16.0)
LOOK = {"GaugeBody": ((0.018, 0.019, 0.021), 0.55, 0.0, 0.0), "GaugeShell": ((0.78, 0.42, 0.02), 0.42, 0.0, 0.0),
        "GaugeRubber": ((0.012, 0.012, 0.013), 0.75, 0.0, 0.0), "GaugeSteel": ((0.55, 0.55, 0.56), 0.28, 1.0, 0.0),
        "GaugeLCD": ((0.36, 0.42, 0.33), 0.18, 0.0, 0.25), "GaugeInk": ((0.01, 0.012, 0.01), 0.5, 0.0, 0.0),
        "GaugePrint": ((0.75, 0.75, 0.72), 0.5, 0.0, 0.0)}
ASSETS, EDIT = u.EditorAssetLibrary, u.MaterialEditingLibrary


def base():
    """One parent material: colour, roughness, metal and a faint glow for the display."""
    path = DIR + "/M_GaugeSurface"
    if ASSETS.does_asset_exist(path):
        return u.load_asset(path)
    made = u.AssetToolsHelpers.get_asset_tools().create_asset("M_GaugeSurface", DIR, u.Material, u.MaterialFactoryNew())
    colour = EDIT.create_material_expression(made, u.MaterialExpressionVectorParameter)
    colour.set_editor_property("parameter_name", "Colour")
    EDIT.connect_material_property(colour, "", u.MaterialProperty.MP_BASE_COLOR)
    glow = EDIT.create_material_expression(made, u.MaterialExpressionMultiply)
    EDIT.connect_material_expressions(colour, "", glow, "A")
    for name, prop, target in (("Roughness", u.MaterialProperty.MP_ROUGHNESS, None),
                               ("Metallic", u.MaterialProperty.MP_METALLIC, None), ("Glow", None, "B")):
        value = EDIT.create_material_expression(made, u.MaterialExpressionScalarParameter)
        value.set_editor_property("parameter_name", name)
        if prop:
            EDIT.connect_material_property(value, "", prop)
        else:
            EDIT.connect_material_expressions(value, "", glow, target)
    EDIT.connect_material_property(glow, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    EDIT.recompile_material(made)
    assert ASSETS.save_loaded_asset(made, False)
    return made


def instance(name):
    path = "%s/MI_%s" % (DIR, name)
    made = u.load_asset(path) if ASSETS.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_" + name, DIR, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    colour, rough, metal, glow = LOOK[name]
    EDIT.set_material_instance_parent(made, base())
    EDIT.set_material_instance_vector_parameter_value(made, "Colour", u.LinearColor(*colour, 1.0))
    for key, value in (("Roughness", rough), ("Metallic", metal), ("Glow", glow)):
        EDIT.set_material_instance_scalar_parameter_value(made, key, value)
    assert ASSETS.save_loaded_asset(made, False)
    return made


ASSETS.make_directory(DIR)
folder = Path(tempfile.mkdtemp(prefix="gauge_"))
script = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts/Blender/make_tread_gauge.py"
made = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(script), "--", str(folder)],
                      capture_output=True, text=True, timeout=600)
assert "GAUGE_DONE" in made.stdout, made.stdout[-2000:] + made.stderr[-2000:]
print("\n".join(line for line in made.stdout.splitlines() if line.startswith("GAUGE_PART")))

tasks = []
for name in PARTS + SEGMENTS:
    task = u.AssetImportTask()
    task.filename, task.destination_path = str(folder / ("SM_%s.fbx" % name)), DIR
    task.automated, task.replace_existing, task.save = True, True, True
    tasks.append(task)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
looks = {name: instance(name) for name in LOOK}
meshes = {}
for name in PARTS + SEGMENTS:
    mesh = u.load_asset("%s/SM_%s" % (DIR, name))
    assert mesh, name
    slots = list(mesh.static_materials)
    for i, slot in enumerate(slots):
        key = str(slot.material_slot_name).split("_")[0] if str(slot.material_slot_name) not in LOOK else str(slot.material_slot_name)
        key = next(k for k in LOOK if k in str(slot.material_slot_name) or k in key)
        mesh.set_material(i, looks[key])
    mesh.set_editor_property("nanite_settings", u.MeshNaniteSettings(enabled=False))
    assert ASSETS.save_loaded_asset(mesh, False)
    e = mesh.get_bounds().box_extent
    print("GAUGE_MESH %s slots=%s size=%.1fx%.1fx%.1f" % (
        name, [str(s.material_slot_name) for s in mesh.static_materials], 2 * e.x, 2 * e.y, 2 * e.z))
    meshes[name] = mesh
# Imported materials and textures are not used: the parts carry their own.
for path in ASSETS.list_assets(DIR, recursive=False):
    asset = path.split(".")[0]
    if not asset.split("/")[-1].startswith(("SM_Gauge", "MI_Gauge", "M_GaugeSurface")):
        ASSETS.delete_asset(asset)

player = u.load_asset(PLAYER)
sub, lib = u.get_engine_subsystem(u.SubobjectDataSubsystem), u.SubobjectDataBlueprintFunctionLibrary
handles = {str(lib.get_variable_name(lib.get_data(h))): h for h in sub.k2_gather_subobject_data_for_blueprint(player)}
for name in SEGMENTS:
    if name not in handles:
        handle, reason = sub.add_new_subobject(u.AddNewSubobjectParams(
            parent_handle=handles["GaugeGrip"], new_class=u.StaticMeshComponent, blueprint_context=player))
        assert lib.is_handle_valid(handle) and sub.rename_subobject(handle, name), reason
        handles[name] = handle
for name in PARTS + SEGMENTS:
    comp = lib.get_object(lib.get_data(handles[name]))
    comp.modify()
    if name in SEGMENTS:  # in the grip's own space, unlit until there is a reading
        comp.set_static_mesh(meshes[name])
        comp.set_editor_property("override_materials", [])
        comp.set_editor_property("visible", False)
        comp.set_editor_property("cast_shadow", False)
        comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        for key, value in (("relative_location", u.Vector(0, 0, 0)), ("relative_rotation", u.Rotator()),
                           ("relative_scale3d", u.Vector(1, 1, 1))):
            comp.set_editor_property(key, value)
        continue
    comp.set_static_mesh(meshes[name])
    comp.set_editor_property("override_materials", [])
    comp.set_editor_property("relative_location", AT)
    comp.set_editor_property("relative_rotation", POSE)
    comp.set_editor_property("relative_scale3d", u.Vector(1, 1, 1))
u.BlueprintEditorLibrary.compile_blueprint(player)
assert "ERROR" not in str(player.get_editor_property("status")).upper()
assert ASSETS.save_loaded_asset(player, False)
print("GAUGE_PASS")
