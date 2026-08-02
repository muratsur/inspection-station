"""Log the Blueprint-editing surface exposed by this Unreal build."""

import unreal


def relevant(names):
    keys = ("graph", "node", "function", "member", "variable", "event")
    return [name for name in names if any(key in name.lower() for key in keys)]


blueprint = unreal.load_asset("/Game/InspectionStation/Blueprints/BP_InspectableCar")
unreal.log(f"BP_API BlueprintEditorLibrary={relevant(dir(unreal.BlueprintEditorLibrary))}")
unreal.log(
    "BP_API BlueprintEditorLibraryNav="
    + str(
        [
            name
            for name in dir(unreal.BlueprintEditorLibrary)
            if any(key in name.lower() for key in ("open", "focus", "select", "bring", "clipboard"))
        ]
    )
)
unreal.log(f"BP_API BlueprintAsset={relevant(dir(blueprint))}")

generated_class = blueprint.generated_class()
unreal.log(f"BP_API GeneratedClass={relevant(dir(generated_class))}")

default_object = unreal.get_default_object(generated_class)
unreal.log(f"BP_API DefaultObject={relevant(dir(default_object))}")

library = unreal.BlueprintEditorLibrary
unreal.log(f"BP_API GraphNames={library.list_graph_names(blueprint)}")
unreal.log(f"BP_API Functions={library.list_functions(blueprint)}")
unreal.log(f"BP_API Events={library.list_events(blueprint)}")
graphs = library.list_graphs(blueprint)
for graph in graphs:
    unreal.log(
        f"BP_API Graph name={graph.get_name()} "
        f"surface={relevant(dir(graph))} full_surface={dir(graph)}"
    )
    if graph.get_name() in ("ResetCar", "EventGraph"):
        try:
            nodes = graph.get_editor_property("nodes")
            unreal.log(f"BP_API Nodes graph={graph.get_name()} count={len(nodes)}")
            for node in nodes:
                title = library.get_node_title(node)
                pos = library.get_node_pos(node)
                unreal.log(
                    f"BP_NODE graph={graph.get_name()} title={title} "
                    f"class={node.get_class().get_name()} pos={pos} "
                    f"surface={relevant(dir(node))}"
                )
        except Exception as exc:
            unreal.log_error(f"BP_API node_read_failed graph={graph.get_name()} error={exc}")
