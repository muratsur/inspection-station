import unreal

from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"


def find_graph(blueprint, name):
    for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint):
        if graph.get_name() == name:
            return graph
    raise RuntimeError(f"Graph not found: {name}")


blueprint = unreal.load_asset(ASSET_PATH)
if not blueprint:
    raise RuntimeError(f"Blueprint not found: {ASSET_PATH}")

reset_graph = find_graph(blueprint, "ResetCar")
make_vectors = BlueprintTools.find_nodes(reset_graph)

spawn_node = None
spawn_info = None
for node in make_vectors:
    info = BlueprintTools._get_node_info(node)
    if int(info.position.x) != 55160:
        continue
    values = {pin.name: pin.value for pin in info.input_pins}
    if values.get("Y") == "2000.0" and values.get("Z") == "46.0":
        spawn_node = node
        spawn_info = info
        break

if not spawn_node or not spawn_info:
    candidates = []
    for node in make_vectors:
        info = BlueprintTools._get_node_info(node)
        values = {pin.name: pin.value for pin in info.input_pins}
        if values.get("Y") == "2000.0":
            candidates.append((int(info.position.x), int(info.position.y), values))
    raise RuntimeError(f"Exact ResetCar spawn vector not found. Candidates: {candidates}")

y_pin = next(pin for pin in spawn_info.input_pins if pin.name == "Y")
BlueprintTools.set_pin_value(y_pin.pin_id, "3000.0")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_asset(ASSET_PATH, only_if_is_dirty=False):
    raise RuntimeError("Failed to save BP_InspectableCar")

unreal.log(
    f"ARRIVAL_SPAWN_FIXED graph=ResetCar node_x={int(spawn_info.position.x)} "
    f"old_y=2000.0 new_y={BlueprintTools.get_pin_value(y_pin.pin_id)}"
)
