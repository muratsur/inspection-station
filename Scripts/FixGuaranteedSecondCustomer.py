"""Guarantee the next customer through the authored departure state machine."""

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"


def graph_named(blueprint, graph_name):
    return next(
        graph
        for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint)
        if graph.get_name() == graph_name
    )


def node_named(graph, node_name):
    return next(
        node for node in BlueprintTools.find_nodes(graph) if node.get_name() == node_name
    )


def pin_named(node, direction, pin_name):
    info = BlueprintTools._get_node_info(node)
    pins = info.output_pins if direction == "out" else info.input_pins
    return next(pin for pin in pins if pin.name == pin_name)


def set_input(graph, node_name, pin_name, value):
    pin = pin_named(node_named(graph, node_name), "in", pin_name)
    BlueprintTools.set_pin_value(pin.pin_id, value)
    if BlueprintTools.get_pin_value(pin.pin_id) != value:
        raise RuntimeError(f"Failed to set {node_name}.{pin_name}={value}")


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")

event_graph = graph_named(blueprint, "EventGraph")

# In Phase 2, reaching WP=0 now completes departure instead of requiring three
# waypoints. The target is Y=750, only 290 cm beyond the inspection position.
set_input(event_graph, "K2Node_CallFunction_5841", "Value", "0")

# Door animation must never block the customer transaction. Actor movement uses
# teleport-style SetActorLocation, so this is safe even while a panel animates.
set_input(event_graph, "K2Node_CallFunction_5806", "Value", "0.0")

completion_branch = node_named(event_graph, "K2Node_IfThenElse_496")
reset_call = node_named(event_graph, "K2Node_CallFunction_5843")
completion_else = pin_named(completion_branch, "out", "else")
reset_execute = pin_named(reset_call, "in", "execute")
connected = {str(pin_id) for pin_id in completion_else.connected_pins}
if str(reset_execute.pin_id) not in connected:
    BlueprintTools.connect_pins(completion_else.pin_id, reset_execute.pin_id)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log(
    "GUARANTEED_SECOND_CUSTOMER_FIXED owner=Phase2Waypoint0 "
    "departure_target_y=750 door_gate=disabled"
)