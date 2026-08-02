"""Pause world simulation behind the title screen and start the car on Begin Shift."""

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

construct = find_node(graph, "K2Node_Event_1")
start_clicked = find_node(graph, "K2Node_ComponentBoundEvent_0")
get_car = find_node(graph, "K2Node_CallFunction_8")
reset_car = find_node(graph, "K2Node_CallFunction_9")
unpause = find_node(graph, "K2Node_CallFunction_1")
game_input = find_node(graph, "K2Node_CallFunction_2")

# Reuse a previously-created pause node when rerunning the repair.
pause_node = None
for candidate in BlueprintTools.find_nodes(graph):
    info = BlueprintTools._get_node_info(candidate)
    if info.type_id != "Game|SetGamePaused" or candidate == unpause:
        continue
    paused_pin = next((p for p in info.input_pins if p.name == "bPaused"), None)
    if paused_pin and BlueprintTools.get_pin_value(paused_pin.pin_id) == "true":
        pause_node = candidate
        break

if pause_node is None:
    pause_node = BlueprintTools.create_node(
        graph, "Game|SetGamePaused", unreal.IntPoint(280, 208)
    )
    pause_info = BlueprintTools._get_node_info(pause_node)
    BlueprintTools.set_pin_value(pin(pause_info, "in", "bPaused").pin_id, "true")
else:
    pause_info = BlueprintTools._get_node_info(pause_node)

construct_info = BlueprintTools._get_node_info(construct)
start_info = BlueprintTools._get_node_info(start_clicked)
get_car_info = BlueprintTools._get_node_info(get_car)
reset_info = BlueprintTools._get_node_info(reset_car)
unpause_info = BlueprintTools._get_node_info(unpause)
game_input_info = BlueprintTools._get_node_info(game_input)

if not pin(construct_info, "out", "then").connected_pins:
    BlueprintTools.connect_pins(
        pin(construct_info, "out", "then").pin_id,
        pin(pause_info, "in", "execute").pin_id,
    )

# Unpause before ResetCar. Resetting while the world is paused allowed the first
# resumed Tick to receive the menu's accumulated delta and finish the whole
# outside-to-bay approach in one frame.
old_links = (
    (pin(start_info, "out", "then"), pin(get_car_info, "in", "execute")),
    (pin(get_car_info, "out", "then"), pin(reset_info, "in", "execute")),
    (pin(reset_info, "out", "then"), pin(unpause_info, "in", "execute")),
    (pin(unpause_info, "out", "then"), pin(game_input_info, "in", "execute")),
)
for output_pin, input_pin in old_links:
    try:
        BlueprintTools.break_pins(output_pin.pin_id, input_pin.pin_id)
    except Exception:
        pass

new_links = (
    (pin(start_info, "out", "then"), pin(unpause_info, "in", "execute")),
    (pin(unpause_info, "out", "then"), pin(get_car_info, "in", "execute")),
    (pin(get_car_info, "out", "then"), pin(reset_info, "in", "execute")),
    (pin(reset_info, "out", "then"), pin(game_input_info, "in", "execute")),
)
for output_pin, input_pin in new_links:
    BlueprintTools.connect_pins(output_pin.pin_id, input_pin.pin_id)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save WBP_MainMenu")

unreal.log("MAIN_MENU_START_GATE_FIXED construct_pauses=true begin_shift_unpauses_then_resets=true")
