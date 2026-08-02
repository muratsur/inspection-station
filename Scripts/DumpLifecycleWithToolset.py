"""Dump BP_InspectableCar lifecycle graphs through UE 5.8 BlueprintTools."""

import unreal

from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
OUTPUT_PATH = r"C:\Users\Murat\Projects\InspectionStation\Saved\LifecycleToolsetDump.txt"


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")

lines = []
for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
    if graph.get_name() not in ("EventGraph", "ResetCar", "Report"):
        continue
    lines.append(f"GRAPH {graph.get_name()}")
    for node in BlueprintTools.find_nodes(graph):
        info = BlueprintTools._get_node_info(node)
        lines.append(
            f"NODE {node.get_name()} pos=({info.position.x},{info.position.y}) "
            f"type={info.type_id}"
        )
        for direction, pins in (("IN", info.input_pins), ("OUT", info.output_pins)):
            for pin in pins:
                connections = []
                for connected in pin.connected_pins:
                    connected_node = connected.node
                    connections.append(
                        f"{connected_node.get_name()}:pin{connected.index_id}"
                    )
                if pin.value or connections or pin.name in ("execute", "then"):
                    lines.append(
                        f"  {direction} {pin.name!r} value={pin.value!r} "
                        f"links={connections}"
                    )

with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
    handle.write("\n".join(lines))

unreal.log(f"LIFECYCLE_TOOLSET_DUMP_WRITTEN {OUTPUT_PATH} lines={len(lines)}")
