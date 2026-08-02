import unreal


BLUEPRINT_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
OPEN_DOOR_Z = "235.0"
OUTSIDE_SPAWN_Y = "3000.0"


def find_graph(blueprint, graph_name):
    for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
        if graph.get_name() == graph_name:
            return graph
    raise RuntimeError(f"Graph not found: {graph_name}")


def find_node(graph, node_name):
    for node in graph.get_editor_property("nodes"):
        if node.get_name() == node_name:
            return node
    raise RuntimeError(f"Node not found: {graph.get_name()}.{node_name}")


def set_pin_default(node, pin_name, value):
    for pin in node.get_editor_property("pins"):
        if pin.get_name() == pin_name:
            old_value = str(pin.get_editor_property("default_value"))
            pin.set_editor_property("default_value", value)
            unreal.log(
                f"TUNE_PIN {node.get_graph().get_name()}.{node.get_name()}.{pin_name}: "
                f"{old_value} -> {value}"
            )
            return
    raise RuntimeError(f"Pin not found: {node.get_name()}.{pin_name}")


blueprint = unreal.load_asset(BLUEPRINT_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {BLUEPRINT_PATH}")

event_graph = find_graph(blueprint, "EventGraph")
reset_graph = find_graph(blueprint, "ResetCar")

# The original door mesh is roughly 300 cm tall. Moving its base to 305 cm
# hides it above the wall. A 235 cm cap clears the vehicle while leaving the
# sectional door visibly parked in the overhead track.
set_pin_default(find_node(event_graph, "K2Node_CallFunction_5852"), "Value", OPEN_DOOR_Z)
set_pin_default(find_node(event_graph, "K2Node_CallFunction_5865"), "Value", OPEN_DOOR_Z)

# Begin each shift far enough beyond the entrance that the approach is visible
# instead of looking like a spawn on the inspection platform.
set_pin_default(find_node(reset_graph, "K2Node_CallFunction_89"), "Y", OUTSIDE_SPAWN_Y)

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_loaded_asset(blueprint, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log("GARAGE_ARRIVAL_TUNED")
