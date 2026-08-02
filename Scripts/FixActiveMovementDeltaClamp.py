"""Clamp the active customer-car movement delta to prevent resume-frame teleporting."""

import unreal

from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
CLAMP_NODE_NAME = "K2Node_CallFunction_CodexMovementDeltaClamp"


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
graph = graph_named(blueprint, "EventGraph")

tick_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_Event_2"))
move_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_5808"))

clamp_node = next(
    (node for node in BlueprintTools.find_nodes(graph) if node.get_name() == CLAMP_NODE_NAME),
    None,
)
if clamp_node is None:
    clamp_node = BlueprintTools.create_node(
        graph, "Math|Float|Clamp(Float)", unreal.IntPoint(28920, 720)
    )
    try:
        clamp_node.rename(CLAMP_NODE_NAME)
    except Exception:
        pass
clamp_info = BlueprintTools._get_node_info(clamp_node)

BlueprintTools.set_pin_value(pin(clamp_info, "in", "Min").pin_id, "0.0")
BlueprintTools.set_pin_value(pin(clamp_info, "in", "Max").pin_id, "0.05")

try:
    BlueprintTools.break_pins(
        pin(tick_info, "out", "DeltaSeconds").pin_id,
        pin(move_info, "in", "DeltaTime").pin_id,
    )
except Exception:
    pass

BlueprintTools.connect_pins(
    pin(tick_info, "out", "DeltaSeconds").pin_id,
    pin(clamp_info, "in", "Value").pin_id,
)
BlueprintTools.connect_pins(
    pin(clamp_info, "out", "ReturnValue").pin_id,
    pin(move_info, "in", "DeltaTime").pin_id,
)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log("ACTIVE_MOVEMENT_DELTA_CLAMP_FIXED max_delta=0.05")
