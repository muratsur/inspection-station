"""Repair the nodes that are connected to the active BP_InspectableCar Tick chain."""

import unreal

from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"


def graph_named(blueprint, graph_name):
    for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
        if graph.get_name() == graph_name:
            return graph
    raise RuntimeError(f"Graph not found: {graph_name}")


def node_named(graph, node_name):
    for node in BlueprintTools.find_nodes(graph):
        if node.get_name() == node_name:
            return node, BlueprintTools._get_node_info(node)
    raise RuntimeError(f"Node not found: {graph.get_name()}.{node_name}")


def set_input(graph, node_name, pin_name, value):
    _node, info = node_named(graph, node_name)
    pin = next((candidate for candidate in info.input_pins if candidate.name == pin_name), None)
    if pin is None:
        raise RuntimeError(f"Pin not found: {node_name}.{pin_name}")
    old_value = BlueprintTools.get_pin_value(pin.pin_id)
    BlueprintTools.set_pin_value(pin.pin_id, value)
    new_value = BlueprintTools.get_pin_value(pin.pin_id)
    if new_value != value:
        raise RuntimeError(f"Pin write failed: {node_name}.{pin_name} expected={value} actual={new_value}")
    unreal.log(f"ACTIVE_PIN_CHANGED {node_name}.{pin_name} {old_value} -> {new_value}")


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")

event_graph = graph_named(blueprint, "EventGraph")
reset_graph = graph_named(blueprint, "ResetCar")

# These are the two MakeLiteralFloat nodes wired into the active Tick door targets.
# The sectional visual needs enough controller travel to carry its bottom slat
# through the 250 cm vertical track and around the 70 cm quarter-turn.
set_input(event_graph, "K2Node_CallFunction_5852", "Value", "366.0")
set_input(event_graph, "K2Node_CallFunction_5865", "Value", "366.0")

# Hold the car until most of the opening is clear, while retaining margin below
# the controller's 360.34 cm of travel.
set_input(event_graph, "K2Node_CallFunction_5806", "Value", "280.0")

# The departure route ends at Y=2000. Reset just beyond it so the next customer
# is visible within about four seconds instead of waiting another ten seconds.
set_input(reset_graph, "K2Node_CallFunction_89", "Y", "2200.0")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log("ACTIVE_ARRIVAL_AND_DOORS_FIXED door_open_z=366 clearance=280 spawn_y=2200")
