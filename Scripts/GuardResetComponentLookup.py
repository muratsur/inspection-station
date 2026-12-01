"""Guard ResetCar's optional component lookup before indexing it."""

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

path = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
bp = unreal.load_asset(path)
graph = next(g for g in unreal.BlueprintEditorLibrary.list_graphs(bp) if g.get_name() == "ResetCar")
nodes = {n.get_name(): n for n in BlueprintTools.find_nodes(graph)}


def pin(node, direction, name):
    info = BlueprintTools._get_node_info(node)
    pins = info.input_pins if direction == "in" else info.output_pins
    return next(p for p in pins if p.name == name)


sound = nodes["K2Node_CallFunction_419"]
lookup = nodes["K2Node_CallFunction_420"]
cast = nodes["K2Node_DynamicCast_1"]
if not any(p.node == cast for p in pin(sound, "out", "then").connected_pins):
    raise RuntimeError("Expected original reset wiring; guard may already be installed")
valid = BlueprintTools.create_node(graph, "Utilities|Array|IsValidIndex", unreal.IntPoint(120700, 300))
branch = BlueprintTools.create_node(graph, "Utilities|FlowControl|Branch", unreal.IntPoint(121000, 300))
try:
    BlueprintTools.connect_pins(pin(lookup, "out", "ReturnValue").pin_id, pin(valid, "in", "TargetArray").pin_id)
    BlueprintTools.set_pin_value(pin(valid, "in", "IndexToTest").pin_id, "0")
    BlueprintTools.connect_pins(pin(valid, "out", "ReturnValue").pin_id, pin(branch, "in", "Condition").pin_id)
    BlueprintTools.break_pins(pin(sound, "out", "then").pin_id, pin(cast, "in", "execute").pin_id)
    BlueprintTools.connect_pins(pin(sound, "out", "then").pin_id, pin(branch, "in", "execute").pin_id)
    BlueprintTools.connect_pins(pin(branch, "out", "then").pin_id, pin(cast, "in", "execute").pin_id)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
        raise RuntimeError("Could not save Blueprint")
except Exception:
    BlueprintTools.delete_node(branch)
    BlueprintTools.delete_node(valid)
    BlueprintTools.connect_pins(pin(sound, "out", "then").pin_id, pin(cast, "in", "execute").pin_id)
    raise

unreal.log("RESET_COMPONENT_GUARD_SAVED")
