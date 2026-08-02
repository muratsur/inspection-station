"""Make a completed verdict reliably hand the car to the departure lifecycle."""

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"


def graph_named(blueprint, name):
    for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
        if graph.get_name() == name:
            return graph
    raise RuntimeError(f"Graph not found: {name}")


blueprint = unreal.load_asset(ASSET_PATH)
graph = graph_named(blueprint, "Report")
timer_node = next(
    (node for node in BlueprintTools.find_nodes(graph) if node.get_name() == "K2Node_VariableSet_78"),
    None,
)
if timer_node is None:
    raise RuntimeError("Final Report DepartTimer node not found")

info = BlueprintTools._get_node_info(timer_node)
timer_pin = next((pin for pin in info.input_pins if pin.name == "DepartTimer"), None)
if timer_pin is None:
    raise RuntimeError("Final Report DepartTimer pin not found")

# The old three-second timer can remain stranded in inspection Phase 1 after a
# verdict. A one-frame positive value preserves the event-graph handoff while
# making the transition deterministic on the following Tick.
BlueprintTools.set_pin_value(timer_pin.pin_id, "0.01")
actual = BlueprintTools.get_pin_value(timer_pin.pin_id)
if actual != "0.01":
    raise RuntimeError(f"DepartTimer write failed: {actual}")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log("DECISION_DEPARTURE_HANDOFF_FIXED depart_timer=0.01")
