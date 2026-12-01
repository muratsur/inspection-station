"""Align the top of the 4 cm lift deck with the garage driveway at Z=0."""
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as BP

lift = unreal.load_asset('/Game/InspectionStation/Blueprints/BP_DepartureLift')
graph = BP.get_graph(lift, 'EventGraph')
nodes = {node.get_name(): node for node in BP.find_nodes(graph)}
for index, previous in ((12, -40), (15, 6)):
    info = BP._get_node_info(nodes[f'K2Node_CallFunction_{index}'])
    pins = {pin.name: pin for pin in info.input_pins}
    assert info.type_id.endswith('|MakeVector')
    assert float(pins['X'].value) == 300 and float(pins['Y'].value) == 1350
    assert not pins['Z'].connected_pins and float(pins['Z'].value) in (previous, -2)
    BP.set_pin_value(pins['Z'].pin_id, '-2.0')
unreal.BlueprintEditorLibrary.compile_blueprint(lift)
if not unreal.EditorAssetLibrary.save_loaded_asset(lift, False):
    raise RuntimeError('Could not save garage lift alignment')
unreal.log('GARAGE_LIFT_FLUSH_SAVED')
