"""Four tubular floor lights beside the lift bay, on while the car is up, lit by a spotlight on each side.

They live in BP_BayLift, so the level itself is not edited. They stay well under the lamp the player can buy
(1200 at 450 cm, at head height): enough to read the underside by, not to inspect it.

Idempotent. Prints PIT_PASS.
"""
import sys
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from underbody_hoses import tube

LIFT, DIR = "/Game/InspectionStation/BP_BayLift", "/Game/InspectionStation/Lift/"
HALF, RADIUS = 37.0, 2.1
# Two shadowed spotlights cost 0.8 ms where a rect light in each tube cost 2.1 and looked the same.
CANDELAS = 3.4
SPOTS = [(335.0, 460.0), (565.0, 460.0)]  # between the lift arms
BAY = u.Vector(450, 460, 0)
# Clear of the lift arms (y 423-442 and 478-497) and of the widest body (x 346-554).
PLACES = [(x, y) for x in (335.0, 565.0) for y in (375.0, 545.0)]
ASSETS, EDITS = u.EditorAssetLibrary, u.GeometryScript_MeshEdits


def glow():
    path = DIR + "M_PitGlow"
    if ASSETS.does_asset_exist(path):
        return u.load_asset(path)
    asset = u.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_PitGlow", DIR.rstrip("/"), u.Material, u.MaterialFactoryNew())
    asset.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
    colour = u.MaterialEditingLibrary.create_material_expression(asset, u.MaterialExpressionConstant3Vector)
    colour.set_editor_property("constant", u.LinearColor(1.9, 2.1, 2.2, 1.0))
    u.MaterialEditingLibrary.connect_material_property(colour, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    u.MaterialEditingLibrary.recompile_material(asset)
    assert ASSETS.save_loaded_asset(asset, False)
    return asset


def mesh(name, pieces, material):
    """pieces: (from x, to x, radius), round, along X."""
    made = u.DynamicMesh()
    for x0, x1, r in pieces:
        EDITS.append_buffers_to_mesh(made, tube([(x0, 0, 0), (x1, 0, 0)], r, sides=24), 0)
    path = DIR + name
    if ASSETS.does_asset_exist(path):
        asset = u.load_asset(path)
        keep = u.GeometryScriptCopyMeshToAssetOptions()
        keep.enable_recompute_normals, keep.enable_recompute_tangents = False, True
        u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(made, asset, keep, u.GeometryScriptMeshWriteLOD())
    else:
        fresh = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        fresh.enable_recompute_normals, fresh.enable_collision = False, False
        asset, _ = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(made, path, fresh)
    asset.set_editor_property("static_materials", [
        u.StaticMaterial(material_interface=material, material_slot_name="Main")])
    assert ASSETS.save_loaded_asset(asset, False)
    return asset


lamp = mesh("SM_PitTube", [(-HALF, HALF, RADIUS)], glow())
ends = mesh("SM_PitTubeEnds", [(s * HALF - 2.5, s * HALF + 2.5, RADIUS + 0.7) for s in (-1, 1)]
            + [(s * HALF * 0.45 - 0.8, s * HALF * 0.45 + 0.8, RADIUS + 0.45) for s in (-1, 1)],
            u.load_asset("/Game/InspectionStation/Compartment/M_BrushedFastener"))

lift = u.load_asset(LIFT)
sub, lib = u.get_engine_subsystem(u.SubobjectDataSubsystem), u.SubobjectDataBlueprintFunctionLibrary
handles = {str(lib.get_variable_name(lib.get_data(h))): h for h in sub.k2_gather_subobject_data_for_blueprint(lift)}


def component(name, parent, cls):
    if name not in handles:
        handle, reason = sub.add_new_subobject(u.AddNewSubobjectParams(
            parent_handle=handles[parent], new_class=cls, blueprint_context=lift))
        assert lib.is_handle_valid(handle) and sub.rename_subobject(handle, name), reason
        handles[name] = handle
    made = lib.get_object(lib.get_data(handles[name]))
    made.modify()
    return made


root = component("PitLights", "DefaultSceneRoot", u.SceneComponent)
root.set_editor_property("relative_location", u.Vector(-300, -460, 0))  # the actor stands at (300, 460, 0)
for i, (x, y) in enumerate(PLACES):
    for name, parent, asset in (("PitTube%d" % i, "PitLights", lamp), ("PitTubeEnds%d" % i, "DefaultSceneRoot", ends)):
        part = component(name, parent, u.StaticMeshComponent)
        part.set_static_mesh(asset)
        at = u.Vector(x, y, RADIUS + 1.2)
        part.set_editor_property("relative_location", at if parent == "PitLights" else at + u.Vector(-300, -460, 0))
        part.set_editor_property("relative_rotation", u.Rotator(yaw=90.0))
        part.set_editor_property("cast_shadow", False)
        part.set_editor_property("visible", parent != "PitLights")  # off until a car goes up: the menu pauses the tick
        part.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
for i, (x, y) in enumerate(SPOTS):
    light = component("PitSpot%d" % i, "PitLights", u.SpotLightComponent)
    at = u.Vector(x, y, 9.0)
    light.set_editor_property("relative_location", at)
    light.set_editor_property("relative_rotation", u.MathLibrary.find_look_at_rotation(at, BAY + u.Vector(0, 0, 235)))
    light.set_editor_property("mobility", u.ComponentMobility.MOVABLE)
    light.set_editor_property("visible", False)
    for key, value in (("intensity_units", u.LightUnits.CANDELAS), ("intensity", CANDELAS),
                       ("attenuation_radius", 420.0), ("outer_cone_angle", 62.0), ("inner_cone_angle", 30.0),
                       ("use_temperature", True), ("temperature", 5200.0)):
        light.set_editor_property(key, value)
for name, handle in handles.items():  # the rect lights these replaced
    if isinstance(lib.get_object(lib.get_data(handle)), u.RectLightComponent):
        sub.delete_subobject(sub.k2_gather_subobject_data_for_blueprint(lift)[0], handle, lift)
lights = sorted({str(lib.get_variable_name(lib.get_data(h))) for h in sub.k2_gather_subobject_data_for_blueprint(lift)
                 if isinstance(lib.get_object(lib.get_data(h)), u.LocalLightComponent)})
assert lights == ["PitSpot0", "PitSpot1"], lights

if "UpdatePitLight" not in [str(g.get_name()) for g in B.list_graphs(lift)]:
    B.add_function_graph(lift, "UpdatePitLight")
B.compile_blueprint(lift, True)  # so that the new component can be read by name
B.write_graph_dsl(B.get_graph(lift, "UpdatePitLight"),
                  "(fn UpdatePitLight () (Rendering|SetVisibility :self (Variables|Default|GetPitLights) "
                  ":bNewVisibility (> (Variables|Default|GetCarriageHeight) 20.0) :bPropagateToChildren true))")
B.compile_blueprint(lift, True)
written = B.read_graph_dsl(B.get_graph(lift, "UpdatePitLight"))
assert "GetPitLights" in written and "GetCarriageHeight" in written and "true" in written, written

graph = B.get_graph(lift, "EventGraph")
nodes = {B._get_node_info(n).type_id: n for n in B.find_nodes(graph, "")}
if not any(t.endswith("UpdatePitLight") for t in nodes):
    update = next(n for t, n in nodes.items() if t.endswith("UpdateServiceLift"))
    then = next(p for p in B._get_node_info(update).output_pins if p.name == "then")
    assert not then.connected_pins, "something already runs after UpdateServiceLift"
    call = B.create_node(graph, "CallFunction|UpdatePitLight", u.IntPoint(600, 0))
    run = next(p for p in B._get_node_info(call).input_pins if p.name == "execute")
    B.connect_pins(then.pin_id, run.pin_id)
calls = [n for n in B.find_nodes(graph, "") if B._get_node_info(n).type_id.endswith("UpdatePitLight")]
assert len(calls) == 1 and next(
    p for p in B._get_node_info(calls[0]).input_pins if p.name == "execute").connected_pins, "the call is not wired"
B.compile_blueprint(lift, True)
assert "ERROR" not in str(lift.get_editor_property("status")).upper()
assert ASSETS.save_loaded_asset(lift, False)
print("PIT_PASS")
