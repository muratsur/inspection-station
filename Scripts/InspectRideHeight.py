import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

bp = unreal.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
g = next(x for x in unreal.BlueprintEditorLibrary.list_graphs(bp) if x.get_name() == 'ResetCar')
for n in BlueprintTools.find_nodes(g):
    info = BlueprintTools._get_node_info(n)
    if n.get_name() in ('K2Node_CallFunction_294', 'K2Node_CallFunction_89'):
        unreal.log('RIDE_NODE ' + n.get_name() + ' ' + str([(p.name, BlueprintTools.get_pin_value(p.pin_id), str(p.connected_pins)) for p in info.input_pins]))
