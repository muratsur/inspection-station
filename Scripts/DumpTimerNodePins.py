import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

bp = unreal.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
graph = next(g for g in unreal.BlueprintEditorLibrary.list_graphs(bp) if g.get_name() == 'Report')
info = BlueprintTools.get_node_type_pins(graph, 'Utilities|Time|SetTimerbyFunctionName')
unreal.log(f'TIMER_NODE_INFO {info}')
