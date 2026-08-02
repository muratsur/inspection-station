"""Dump the current level Blueprint nodes involved in car/door flow."""

import unreal


unreal.EditorLoadingAndSavingUtils.load_map("/Game/InspectionStation/Maps/Lvl_Garage")
world = unreal.EditorLevelLibrary.get_editor_world()
level_script = unreal.GameplayStatics.get_actor_of_class(world, unreal.LevelScriptActor)
if level_script is None:
    raise RuntimeError("Current world has no LevelScriptActor")
generated_class = level_script.get_class()
try:
    blueprint_result = unreal.BlueprintEditorLibrary.get_blueprint_for_class(
        generated_class
    )
    blueprint = blueprint_result[0] if isinstance(blueprint_result, tuple) else blueprint_result
except Exception:
    blueprint = None
if blueprint is None:
    raise RuntimeError(
        f"Cannot resolve Blueprint from generated class {generated_class.get_path_name()}"
    )

unreal.log(
    f"CAR_FLOW_AUDIT level_script={level_script.get_path_name()} "
    f"class={generated_class.get_path_name()} outer={blueprint.get_path_name()}"
)

graphs = list(unreal.BlueprintEditorLibrary.list_graphs(blueprint) or [])

for graph in graphs:
    unreal.log(f"CAR_FLOW_AUDIT GRAPH name={graph.get_name()}")
    unreal.log(
        "CAR_FLOW_AUDIT GRAPH_API "
        + ",".join(name for name in dir(graph) if "node" in name.lower() or "object" in name.lower())
    )
    unreal.log(
        "CAR_FLOW_AUDIT UNREAL_API "
        + ",".join(name for name in dir(unreal) if "outer" in name.lower() or "object" in name.lower())
    )
    try:
        nodes = list(graph.get_editor_property("nodes") or [])
    except Exception as error:
        unreal.log_warning(f"CAR_FLOW_AUDIT graph_nodes_error={error}")
        continue
    for node in nodes:
        try:
            title = node.get_node_title(unreal.NodeTitleType.FULL_TITLE)
        except Exception:
            title = node.get_name()
        text = f"{node.get_name()} {title} {node.get_class().get_name()}"
        if any(token in text.lower() for token in (
            "queue", "exit", "door", "location", "timeline", "move", "lerp",
            "delay", "begin", "shift", "play", "actor", "car",
        )):
            unreal.log(f"CAR_FLOW_AUDIT NODE {text}")
            try:
                for pin in list(node.get_editor_property("pins") or []):
                    default = str(pin.get_editor_property("default_value"))
                    links = [linked.get_path_name() for linked in list(pin.linked_to)]
                    if default or links:
                        unreal.log(
                            f"CAR_FLOW_AUDIT PIN node={node.get_name()} "
                            f"name={pin.get_name()} default={default!r} links={links}"
                        )
            except Exception as error:
                unreal.log_warning(f"CAR_FLOW_AUDIT pin_error node={node.get_name()} {error}")

unreal.log("CAR_FLOW_AUDIT COMPLETE")
