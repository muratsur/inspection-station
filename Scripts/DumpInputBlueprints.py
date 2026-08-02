import pathlib
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

ASSETS = (
    "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter",
    "/Game/FirstPerson/Blueprints/BP_FirstPersonPlayerController",
    "/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode",
)
OUTPUT = pathlib.Path(r"C:\Users\Murat\Projects\InspectionStation\Saved\InputBlueprintDump.txt")

lines = []
for asset_path in ASSETS:
    blueprint = unreal.load_asset(asset_path)
    if not blueprint:
        lines.append(f"MISSING {asset_path}")
        continue
    lines.append(f"ASSET {asset_path}")
    for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
        lines.append(f"GRAPH {graph.get_name()}")
        for node in BlueprintTools.find_nodes(graph):
            info = BlueprintTools._get_node_info(node)
            lines.append(f"NODE {node.get_name()} pos=({info.position.x},{info.position.y}) type={info.type_id}")
            for direction, pins in (("IN", info.input_pins), ("OUT", info.output_pins)):
                for pin in pins:
                    links = [f"{p.node.get_name()}:pin{p.index_id}" for p in pin.connected_pins]
                    if pin.value or links or pin.name in ("execute", "then"):
                        lines.append(f"  {direction} {pin.name!r} value={pin.value!r} links={links}")

OUTPUT.write_text("\n".join(lines), encoding="utf-8")
unreal.log(f"INPUT_BLUEPRINT_DUMPED lines={len(lines)} path={OUTPUT}")
