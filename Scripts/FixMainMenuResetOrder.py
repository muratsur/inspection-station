"""Let car BeginPlay settle before resetting it to the outside queue."""

import unreal

from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/UI/WBP_MainMenu"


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


def safe_break(output_pin, input_pin):
    try:
        BlueprintTools.break_pins(output_pin.pin_id, input_pin.pin_id)
    except Exception:
        pass


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")
graph = graph_named(blueprint, "EventGraph")

unpause_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_1"))
get_car_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_8"))
reset_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_9"))
game_input_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_2"))

delay_node = next(
    node
    for node in BlueprintTools.find_nodes(graph)
    if BlueprintTools._get_node_info(node).type_id == "Utilities|FlowControl|Delay"
)
delay_info = BlueprintTools._get_node_info(delay_node)
BlueprintTools.set_pin_value(pin(delay_info, "in", "Duration").pin_id, "0.15")

disable_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_11"))
enable_info = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_12"))

possible_links = (
    (pin(unpause_info, "out", "then"), pin(get_car_info, "in", "execute")),
    (pin(reset_info, "out", "then"), pin(delay_info, "in", "execute")),
    (pin(delay_info, "out", "then"), pin(enable_info, "in", "execute")),
    (pin(reset_info, "out", "then"), pin(game_input_info, "in", "execute")),
)
for output_pin, input_pin in possible_links:
    safe_break(output_pin, input_pin)

links = (
    (pin(unpause_info, "out", "then"), pin(delay_info, "in", "execute")),
    (pin(delay_info, "out", "then"), pin(get_car_info, "in", "execute")),
    (pin(get_car_info, "out", "then"), pin(disable_info, "in", "execute")),
    (pin(disable_info, "out", "then"), pin(reset_info, "in", "execute")),
    (pin(reset_info, "out", "then"), pin(enable_info, "in", "execute")),
    (pin(enable_info, "out", "then"), pin(game_input_info, "in", "execute")),
)
for output_pin, input_pin in links:
    BlueprintTools.connect_pins(output_pin.pin_id, input_pin.pin_id)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save WBP_MainMenu")

unreal.log("MAIN_MENU_RESET_ORDER_FIXED delay_then_reset=true duration=0.15")
