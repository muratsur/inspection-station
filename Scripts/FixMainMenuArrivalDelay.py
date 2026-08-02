"""Reset the first customer only after the paused world has resumed cleanly."""

import unreal

from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/UI/WBP_MainMenu"


def graph_named(blueprint, graph_name):
    for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
        if graph.get_name() == graph_name:
            return graph
    raise RuntimeError(f"Graph not found: {graph_name}")


def find_node(graph, node_name):
    for node in BlueprintTools.find_nodes(graph):
        if node.get_name() == node_name:
            return node
    raise RuntimeError(f"Node not found: {node_name}")


def pin(info, direction, name):
    pins = info.output_pins if direction == "out" else info.input_pins
    result = next((candidate for candidate in pins if candidate.name == name), None)
    if result is None:
        raise RuntimeError(f"Pin not found: {info.type_id}.{name}")
    return result


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")
graph = graph_named(blueprint, "EventGraph")

unpause = find_node(graph, "K2Node_CallFunction_1")
get_car = find_node(graph, "K2Node_CallFunction_8")
unpause_info = BlueprintTools._get_node_info(unpause)
get_car_info = BlueprintTools._get_node_info(get_car)

delay_node = None
for candidate in BlueprintTools.find_nodes(graph):
    info = BlueprintTools._get_node_info(candidate)
    if info.type_id == "Utilities|FlowControl|Delay":
        duration = next((p for p in info.input_pins if p.name == "Duration"), None)
        if duration and BlueprintTools.get_pin_value(duration.pin_id) == "0.15":
            delay_node = candidate
            break

if delay_node is None:
    delay_node = BlueprintTools.create_node(
        graph, "Utilities|FlowControl|Delay", unreal.IntPoint(720, 520)
    )
delay_info = BlueprintTools._get_node_info(delay_node)
BlueprintTools.set_pin_value(pin(delay_info, "in", "Duration").pin_id, "0.15")

unpause_then = pin(unpause_info, "out", "then")
get_execute = pin(get_car_info, "in", "execute")
try:
    BlueprintTools.break_pins(unpause_then.pin_id, get_execute.pin_id)
except Exception:
    pass

BlueprintTools.connect_pins(
    unpause_then.pin_id, pin(delay_info, "in", "execute").pin_id
)
BlueprintTools.connect_pins(
    pin(delay_info, "out", "then").pin_id, get_execute.pin_id
)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save WBP_MainMenu")

unreal.log("MAIN_MENU_ARRIVAL_DELAY_FIXED post_unpause_delay=0.15")
