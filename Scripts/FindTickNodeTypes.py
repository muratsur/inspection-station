"""List WBP_MainMenu node type ids related to actor ticking."""

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

bp = unreal.load_asset("/Game/InspectionStation/UI/WBP_MainMenu")
graph = next(
    graph
    for graph in unreal.BlueprintEditorLibrary.list_graphs(bp)
    if graph.get_name() == "EventGraph"
)
matches = []
for query in ("Tick", "ActorTick", "SetActor"):
    for type_id in BlueprintTools.find_node_types(graph, query):
        if "tick" in type_id.lower() or "setactor" in type_id.lower():
            matches.append(type_id)
output = sorted(set(matches))
with open(
    r"C:\Users\Murat\Projects\InspectionStation\Saved\TickNodeTypes.txt",
    "w",
    encoding="utf-8",
) as handle:
    handle.write("\n".join(output))
unreal.log(f"TICK_NODE_TYPES_WRITTEN count={len(output)}")
