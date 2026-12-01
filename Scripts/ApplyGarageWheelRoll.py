"""Drive the four existing wheel pose updates from the active garage movement step."""
import math
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as BP

car = unreal.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
graph = BP.get_graph(car, 'EventGraph')
nodes = {node.get_name(): node for node in BP.find_nodes(graph)}

def pin(node, name, output=False):
    info = BP._get_node_info(nodes[node])
    pins = info.output_pins if output else info.input_pins
    return next(p for p in pins if p.name == name)

def wire(source, target, name):
    BP.connect_pins(pin(source, 'ReturnValue', True).pin_id, pin(target, name).pin_id)

# The rigs face +X and their axles run along component Y. The SUV wheel
# centers are roughly 36 cm above ground. Reverse travel flips the angle.
degrees_per_cm = math.degrees(1.0 / 36.0)
for literal, direction in [('6604', 1), ('6603', -1)]:
    BP.set_pin_value(pin('K2Node_CallFunction_' + literal, 'Value').pin_id,
                     str(direction * degrees_per_cm))

distance = 'K2Node_PromotableOperator_2647'
angle = 'K2Node_PromotableOperator_2648'
wire('K2Node_CallFunction_6621', distance, 'A')  # Same clamped dt as movement
wire('K2Node_Select_633', distance, 'B')         # Current travel speed
wire(distance, angle, 'A')                      # B selects signed degrees/cm
for rotation in ['6632', '6637', '6642', '6647']:
    wire(angle, 'K2Node_CallFunction_' + rotation, 'Angle')

unreal.BlueprintEditorLibrary.compile_blueprint(car)
if not unreal.EditorAssetLibrary.save_loaded_asset(car, only_if_is_dirty=False):
    raise RuntimeError('Could not save wheel roll')
unreal.log('GARAGE_WHEEL_ROLL_SAVED')
