import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

bp = unreal.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
report = next(g for g in unreal.BlueprintEditorLibrary.list_graphs(bp) if g.get_name() == 'Report')
lines = []
for query in ('Phase', 'WP', 'Set Phase', 'Set WP', 'TimerbyFunctionName', 'ResetCar', 'Reset Car'):
    line = f'NODE_TYPES {query}: {BlueprintTools.find_node_types(report, query)}'
    lines.append(line)
    unreal.log(line)

with open(r'C:\Users\Murat\Projects\InspectionStation\Saved\DepartureNodeTypes.txt', 'w', encoding='utf-8') as handle:
    handle.write('\n'.join(lines))
