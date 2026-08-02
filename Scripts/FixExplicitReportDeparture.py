"""Connect the end of Report directly to the active departure state."""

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
    return None


def pin(info, direction, name):
    pins = info.output_pins if direction == "out" else info.input_pins
    result = next((candidate for candidate in pins if candidate.name == name), None)
    if result is None:
        raise RuntimeError(f"Pin not found: {info.type_id}.{name}")
    return result


blueprint = unreal.load_asset(ASSET_PATH)
graph = graph_named(blueprint, "Report")
declaring_class = blueprint.generated_class()
timer_node = find_node(graph, "K2Node_VariableSet_78")
if timer_node is None:
    raise RuntimeError("Final Report timer node not found")

phase_node = find_node(graph, "K2Node_VariableSet_CodexReportPhase2")
if phase_node is None:
    phase_node = BlueprintTools.create_node(
        graph,
        "Variables|Default|SetPhase",
        unreal.IntPoint(46200, 600),
        declaring_class=declaring_class,
    )
    try:
        phase_node.rename("K2Node_VariableSet_CodexReportPhase2")
    except Exception:
        pass

wp_node = find_node(graph, "K2Node_VariableSet_CodexReportWP0")
if wp_node is None:
    wp_node = BlueprintTools.create_node(
        graph,
        "Variables|Default|SetWP",
        unreal.IntPoint(46500, 600),
        declaring_class=declaring_class,
    )
    try:
        wp_node.rename("K2Node_VariableSet_CodexReportWP0")
    except Exception:
        pass

timer_info = BlueprintTools._get_node_info(timer_node)
phase_info = BlueprintTools._get_node_info(phase_node)
wp_info = BlueprintTools._get_node_info(wp_node)

BlueprintTools.set_pin_value(pin(phase_info, "in", "Phase").pin_id, "2")
BlueprintTools.set_pin_value(pin(wp_info, "in", "WP").pin_id, "0")

for output_pin, input_pin in (
    (pin(timer_info, "out", "then"), pin(phase_info, "in", "execute")),
    (pin(phase_info, "out", "then"), pin(wp_info, "in", "execute")),
):
    if not any(p.pin_id == input_pin.pin_id for p in output_pin.connected_pins):
        BlueprintTools.connect_pins(output_pin.pin_id, input_pin.pin_id)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log("EXPLICIT_REPORT_DEPARTURE_FIXED phase=2 wp=0")
