"""Keep every customer on the proven inspection lane and limit door travel."""

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"


def graph_named(blueprint, graph_name):
    for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
        if graph.get_name() == graph_name:
            return graph
    raise RuntimeError(f"Graph not found: {graph_name}")


def set_input(graph, node_name, pin_name, value):
    for node in BlueprintTools.find_nodes(graph):
        if node.get_name() != node_name:
            continue
        info = BlueprintTools._get_node_info(node)
        pin = next((p for p in info.input_pins if p.name == pin_name), None)
        if pin is None:
            raise RuntimeError(f"Pin not found: {node_name}.{pin_name}")
        BlueprintTools.set_pin_value(pin.pin_id, value)
        actual = BlueprintTools.get_pin_value(pin.pin_id)
        if actual != value:
            raise RuntimeError(f"Pin write failed: {node_name}.{pin_name}={actual}")
        unreal.log(f"RELIABLE_LOOP_PIN {graph.get_name()}.{node_name}.{pin_name}={actual}")
        return
    raise RuntimeError(f"Node not found: {graph.get_name()}.{node_name}")


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")

reset_graph = graph_named(blueprint, "ResetCar")
event_graph = graph_named(blueprint, "EventGraph")

# The alternating 150 lane intersects PlayerStart and makes a correctly stopped
# customer look missing. The game currently has one inspection platform, so all
# customers should use its proven X=450 approach until a second bay is authored.
set_input(reset_graph, "K2Node_CallFunction_86", "Value", "450.0")
set_input(reset_graph, "K2Node_CallFunction_87", "Value", "450.0")

# Keep the panel visibly inside the overhead guide rather than translating it
# into the ceiling. The motion gate remains below this travel distance.
set_input(event_graph, "K2Node_CallFunction_5852", "Value", "200.0")
set_input(event_graph, "K2Node_CallFunction_5865", "Value", "200.0")
set_input(event_graph, "K2Node_CallFunction_5806", "Value", "140.0")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log("RELIABLE_SINGLE_BAY_LOOP_FIXED lane_x=450 door_open_z=200 clearance=140")
