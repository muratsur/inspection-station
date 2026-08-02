"""Write BP_InspectableCar graph nodes and pin wiring to Saved for diagnosis."""

import unreal


blueprint = unreal.load_asset("/Game/InspectionStation/Blueprints/BP_InspectableCar")
if blueprint is None:
    raise RuntimeError("BP_InspectableCar not found")

lines = []
try:
    graphs = list(unreal.BlueprintEditorLibrary.list_graphs(blueprint) or [])
    for graph in graphs:
        lines.append(f"GRAPH {graph.get_name()}")
        for node in list(graph.get_editor_property("nodes") or []):
            try:
                title = str(node.get_node_title(unreal.NodeTitleType.FULL_TITLE))
            except Exception:
                title = node.get_name()
            lines.append(
                f"NODE {node.get_name()} class={node.get_class().get_name()} title={title!r}"
            )
            for pin in list(node.get_editor_property("pins") or []):
                default = str(pin.get_editor_property("default_value"))
                links = [linked.get_path_name() for linked in list(pin.linked_to)]
                if default or links:
                    lines.append(f"  PIN {pin.get_name()} default={default!r} links={links}")
except Exception as error:
    import traceback
    lines.append(f"ERROR {error!r}\n{traceback.format_exc()}")

output = r"C:\Users\Murat\Projects\InspectionStation\Saved\InspectableGraph.txt"
with open(output, "w", encoding="utf-8") as handle:
    handle.write("\n".join(lines))
unreal.log(f"INSPECTABLE_GRAPH_WRITTEN {output} lines={len(lines)}")
