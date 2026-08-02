"""Dump WBP_Title graph nodes and links for duplicate pause diagnosis."""

import unreal

from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/UI/WBP_Title"
OUTPUT_PATH = r"C:\Users\Murat\Projects\InspectionStation\Saved\TitleGraphDump.txt"

blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")

lines = []
for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
    lines.append(f"GRAPH {graph.get_name()}")
    for node in BlueprintTools.find_nodes(graph):
        info = BlueprintTools._get_node_info(node)
        lines.append(
            f"NODE {node.get_name()} pos=({info.position.x},{info.position.y}) type={info.type_id}"
        )
        for direction, pins in (("IN", info.input_pins), ("OUT", info.output_pins)):
            for graph_pin in pins:
                connections = [
                    f"{connected.node.get_name()}:pin{connected.index_id}"
                    for connected in graph_pin.connected_pins
                ]
                if graph_pin.value or connections or graph_pin.name in ("execute", "then"):
                    lines.append(
                        f"  {direction} {graph_pin.name!r} value={graph_pin.value!r} links={connections}"
                    )

with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
    handle.write("\n".join(lines))

unreal.log(f"TITLE_GRAPH_DUMP_WRITTEN {OUTPUT_PATH} lines={len(lines)}")
