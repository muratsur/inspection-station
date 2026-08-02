"""Use a deterministic menu start chain now that car movement delta is clamped."""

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

unpause = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_1"))
get_car = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_8"))
reset = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_9"))
delay = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_10"))
disable_tick = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_11"))
enable_tick = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_12"))
game_input = BlueprintTools._get_node_info(find_node(graph, "K2Node_CallFunction_2"))

for output_pin, input_pin in (
    (pin(get_car, "out", "then"), pin(disable_tick, "in", "execute")),
    (pin(disable_tick, "out", "then"), pin(reset, "in", "execute")),
    (pin(reset, "out", "then"), pin(enable_tick, "in", "execute")),
    (pin(enable_tick, "out", "then"), pin(game_input, "in", "execute")),
):
    safe_break(output_pin, input_pin)

for output_pin, input_pin in (
    (pin(unpause, "out", "then"), pin(delay, "in", "execute")),
    (pin(delay, "out", "then"), pin(get_car, "in", "execute")),
    (pin(get_car, "out", "then"), pin(reset, "in", "execute")),
    (pin(reset, "out", "then"), pin(game_input, "in", "execute")),
):
    BlueprintTools.connect_pins(output_pin.pin_id, input_pin.pin_id)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save WBP_MainMenu")

unreal.log("MAIN_MENU_CAR_START_SIMPLIFIED unpause_delay_reset_input=true")
