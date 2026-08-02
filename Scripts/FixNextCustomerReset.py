"""Remove the duplicate timer reset that skips every other garage lane."""

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

ASSET = "/Game/InspectionStation/Blueprints/BP_InspectableCar"


def info_pin(info, direction, name):
    pins = info.output_pins if direction == "out" else info.input_pins
    return next(pin for pin in pins if pin.name == name)


def node_named(graph, name):
    return next(
        node for node in BlueprintTools.find_nodes(graph) if node.get_name() == name
    )


bp = unreal.load_asset(ASSET)
graph = next(
    graph
    for graph in unreal.BlueprintEditorLibrary.list_graphs(bp)
    if graph.get_name() == "Report"
)
nodes = BlueprintTools.find_nodes(graph)
wp = next(
    node for node in nodes if node.get_name() == "K2Node_VariableSet_CodexReportWP0"
)
timer = next(
    (
        node
        for node in nodes
        if node.get_name() == "K2Node_CallFunction_CodexNextCustomerReset"
    ),
    None,
)

event_graph = next(
    graph
    for graph in unreal.BlueprintEditorLibrary.list_graphs(bp)
    if graph.get_name() == "EventGraph"
)
clearance_reset = next(
    (
        node
        for node in BlueprintTools.find_nodes(event_graph)
        if node.get_name() == "K2Node_CallFunction_5843"
    ),
    None,
)
if clearance_reset is None:
    raise RuntimeError("Clearance-driven EventGraph ResetCar node is missing")

reset_graph = next(
    graph
    for graph in unreal.BlueprintEditorLibrary.list_graphs(bp)
    if graph.get_name() == "ResetCar"
)
lane_values = {
    "K2Node_CallFunction_86": "150.0",
    "K2Node_CallFunction_87": "450.0",
}
for node_name, value in lane_values.items():
    value_pin = info_pin(
        BlueprintTools._get_node_info(node_named(reset_graph, node_name)),
        "in",
        "Value",
    )
    BlueprintTools.set_pin_value(value_pin.pin_id, value)
    if BlueprintTools.get_pin_value(value_pin.pin_id) != value:
        raise RuntimeError(f"Failed to restore garage lane {node_name}={value}")

wp_info = BlueprintTools._get_node_info(wp)
removed = False
if timer is not None:
    timer_info = BlueprintTools._get_node_info(timer)
    wp_then = info_pin(wp_info, "out", "then")
    timer_execute = info_pin(timer_info, "in", "execute")
    connected_ids = {str(pin_id) for pin_id in wp_then.connected_pins}
    removed = str(timer_execute.pin_id) in connected_ids
    if removed:
        BlueprintTools.break_pins(wp_then.pin_id, timer_execute.pin_id)

unreal.BlueprintEditorLibrary.compile_blueprint(bp)
if not unreal.EditorAssetLibrary.save_asset(ASSET, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")
unreal.log(
    "ALTERNATING_GARAGE_FLOW_FIXED "
    f"duplicate_timer_disconnected={removed} lanes=[150,450] "
    "clearance_reset=K2Node_CallFunction_5843"
)
