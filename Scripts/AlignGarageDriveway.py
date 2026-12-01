"""Set the two exterior route points to the measured driveway elevation."""
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

vehicle = unreal.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
for graph_name, node_name, original_z in (
    ('ResetCar', 'K2Node_CallFunction_300', -274.0),
    ('EventGraph', 'K2Node_CallFunction_6420', -400.0),
):
    graph = BlueprintTools.get_graph(vehicle, graph_name)
    node = next(node for node in BlueprintTools.find_nodes(graph) if node.get_name() == node_name)
    info = BlueprintTools._get_node_info(node)
    pins = {pin.name: pin for pin in info.input_pins}
    assert info.type_id.endswith('|MakeVector') and float(pins['Y'].value) == 1350
    assert not pins['Z'].connected_pins and float(pins['Z'].value) in (original_z, 0.0)
    BlueprintTools.set_pin_value(pins['Z'].pin_id, '0.0')
