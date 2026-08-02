"""Stop ResetCar from overwriting the actor's outside position via ResetRoot."""

import unreal

from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"


def graph_named(blueprint, name):
    for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
        if graph.get_name() == name:
            return graph
    raise RuntimeError(f"Graph not found: {name}")


def find_node(graph, name):
    for node in BlueprintTools.find_nodes(graph):
        if node.get_name() == name:
            return node
    raise RuntimeError(f"Node not found: {name}")


def pin(info, direction, name):
    candidates = info.output_pins if direction == "out" else info.input_pins
    result = next((candidate for candidate in candidates if candidate.name == name), None)
    if result is None:
        raise RuntimeError(f"Pin not found: {info.type_id}.{name}")
    return result


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")
graph = graph_named(blueprint, "ResetCar")

vector_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_209"))
select_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_Select_60"))

try:
    BlueprintTools.break_pins(
        pin(select_info, "out", "ReturnValue").pin_id,
        pin(vector_info, "in", "Z").pin_id,
    )
except Exception:
    pass

outside_values = {"X": "450.0", "Y": "4500.0", "Z": "46.0"}
for axis, expected in outside_values.items():
    axis_pin = pin(vector_info, "in", axis)
    BlueprintTools.set_pin_value(axis_pin.pin_id, expected)
    actual = BlueprintTools.get_pin_value(axis_pin.pin_id)
    if actual != expected:
        raise RuntimeError(f"Pin write failed: {axis} expected={expected} actual={actual}")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log("RESET_ROOT_OFFSET_FIXED relative_location=(450,4500,46)")
