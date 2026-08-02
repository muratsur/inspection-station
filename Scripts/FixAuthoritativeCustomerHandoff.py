"""Use one deterministic verdict-owned timer for the next customer."""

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


def connected(output_pin, input_pin):
    return str(input_pin.pin_id) in {str(pin_id) for pin_id in output_pin.connected_pins}


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")

report = graph_named(blueprint, "Report")
event_graph = graph_named(blueprint, "EventGraph")

depart_timer = node_named(report, "K2Node_VariableSet_78")
phase_set = node_named(report, "K2Node_VariableSet_CodexReportPhase2")
depart_then = pin_named(depart_timer, "out", "then")
phase_execute = pin_named(phase_set, "in", "execute")
reset_call = next(
    (
        node
        for node in BlueprintTools.find_nodes(report)
        if node.get_name() == "K2Node_CallFunction_AuthoritativeCustomerReset"
    ),
    None,
)
if reset_call is None:
    reset_call = BlueprintTools.create_node(
        report,
        "Functions|Default|ResetCar",
        unreal.IntPoint(46000, 800),
        declaring_class=blueprint.generated_class(),
    )
    try:
        reset_call.rename("K2Node_CallFunction_AuthoritativeCustomerReset")
    except Exception:
        pass
reset_execute = pin_named(reset_call, "in", "execute")
if connected(depart_then, phase_execute):
    BlueprintTools.break_pins(depart_then.pin_id, phase_execute.pin_id)
BlueprintTools.connect_pins(depart_then.pin_id, reset_execute.pin_id)

# Movement remains visual only. It may reach WP=2, but it no longer owns the
# customer transaction, preventing a stalled car or door from blocking service.
native_reset = node_named(event_graph, "K2Node_CallFunction_5843")
native_execute = pin_named(native_reset, "in", "execute")
for source_pin_id in list(native_execute.connected_pins):
    BlueprintTools.break_pins(source_pin_id, native_execute.pin_id)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log(
    "AUTHORITATIVE_CUSTOMER_HANDOFF_FIXED owner=ReportDirectReset "
    "waypoint_reset=disconnected"
)