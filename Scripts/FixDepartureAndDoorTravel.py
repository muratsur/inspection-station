"""Let resolved cars depart near the player and use reliable visible doors."""

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"


def graph_named(blueprint, graph_name):
    return next(
        graph
        for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint)
        if graph.get_name() == graph_name
    )


def node_info(graph, node_name):
    node = next(
        node for node in BlueprintTools.find_nodes(graph) if node.get_name() == node_name
    )
    return BlueprintTools._get_node_info(node)


def pin_named(info, direction, pin_name):
    pins = info.output_pins if direction == "out" else info.input_pins
    return next(pin for pin in pins if pin.name == pin_name)


def set_input(graph, node_name, pin_name, value):
    pin = pin_named(node_info(graph, node_name), "in", pin_name)
    BlueprintTools.set_pin_value(pin.pin_id, value)
    actual = BlueprintTools.get_pin_value(pin.pin_id)
    if actual != value:
        raise RuntimeError(f"Failed to set {node_name}.{pin_name}: {actual}")


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")

event_graph = graph_named(blueprint, "EventGraph")

# Select_544 chooses the player proximity stop by phase. Keep Option 0 wired for
# approaching cars, but make Option 1 false so a departing car cannot be held
# forever merely because the player remains near the inspection bay.
phase_two_proximity = pin_named(
    node_info(event_graph, "K2Node_CommutativeAssociativeBinaryOperator_47"),
    "out",
    "ReturnValue",
)
phase_selector = pin_named(node_info(event_graph, "K2Node_Select_544"), "in", "Option 1")
if phase_selector.connected_pins:
    BlueprintTools.break_pins(phase_two_proximity.pin_id, phase_selector.pin_id)
phase_selector = pin_named(node_info(event_graph, "K2Node_Select_544"), "in", "Option 1")
BlueprintTools.set_pin_value(phase_selector.pin_id, "false")
phase_selector = pin_named(node_info(event_graph, "K2Node_Select_544"), "in", "Option 1")
if phase_selector.connected_pins:
    raise RuntimeError("Phase 2 proximity blocker is still connected")

# The restored original panels need enough vertical travel to clear the opening.
set_input(event_graph, "K2Node_CallFunction_5852", "Value", "330.0")
set_input(event_graph, "K2Node_CallFunction_5865", "Value", "330.0")
set_input(event_graph, "K2Node_CallFunction_5806", "Value", "250.0")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log(
    "DEPARTURE_AND_DOOR_TRAVEL_FIXED phase2_proximity=false "
    "door_open_z=330 clearance=250"
)