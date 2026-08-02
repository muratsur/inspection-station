import unreal


PREFIX = "LIFECYCLE_GRAPH_AUDIT"


def log(message):
    unreal.log(f"{PREFIX} {message}")


def dump_blueprint(path):
    blueprint = unreal.load_asset(path)
    if blueprint is None:
        log(f"MISSING {path}")
        return

    log(f"BLUEPRINT path={path} class={blueprint.get_class().get_name()}")
    for property_name in ("ubergraph_pages", "function_graphs", "macro_graphs"):
        try:
            graphs = list(blueprint.get_editor_property(property_name) or [])
        except Exception as error:
            log(f"PROPERTY_ERROR name={property_name} error={error!r}")
            continue

        for graph in graphs:
            log(f"GRAPH group={property_name} name={graph.get_name()}")
            try:
                nodes = list(graph.get_editor_property("nodes") or [])
            except Exception as error:
                log(f"NODES_ERROR graph={graph.get_name()} error={error!r}")
                continue

            for node in nodes:
                title = node.get_name()
                try:
                    title = node.get_node_title(unreal.NodeTitleType.FULL_TITLE)
                except Exception:
                    pass
                log(
                    f"NODE graph={graph.get_name()} class={node.get_class().get_name()} "
                    f"name={node.get_name()} title={str(title)!r}"
                )


dump_blueprint("/Game/InspectionStation/Blueprints/BP_InspectableCar")
dump_blueprint("/Game/InspectionStation/Blueprints/BP_InspectionGameMode")
log("END")
