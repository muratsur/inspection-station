"""Lower the active customer vehicle variants to the tested ground height."""
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

path = '/Game/InspectionStation/Blueprints/BP_InspectableCar'
bp = unreal.load_asset(path)
graph = next(g for g in unreal.BlueprintEditorLibrary.list_graphs(bp) if g.get_name() == 'ResetCar')
node = next(n for n in BlueprintTools.find_nodes(graph) if n.get_name() == 'K2Node_CallFunction_294')
pin = next(p for p in BlueprintTools._get_node_info(node).input_pins if p.name == 'Value')
old = BlueprintTools.get_pin_value(pin.pin_id)
if old not in ('46.0', '20.0', '0.0'):
    raise RuntimeError('Unexpected ride height: ' + old)
BlueprintTools.set_pin_value(pin.pin_id, '0.0')
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
if not unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False):
    raise RuntimeError('Could not save car Blueprint')
unreal.log('CAR_RIDE_HEIGHT_SAVED old=' + old + ' new=' + BlueprintTools.get_pin_value(pin.pin_id))

