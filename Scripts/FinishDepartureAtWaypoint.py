"""Let the final exterior waypoint advance the queue after a verdict."""
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
bp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
graph=B.get_graph(bp,'Report')
nodes={n.get_name():n for n in B.find_nodes(graph)}
def pin(node,direction,name):
 info=B._get_node_info(nodes[node])
 return next(p for p in (info.input_pins if direction=='in' else info.output_pins) if p.name==name)
timers=['K2Node_CallFunction_AuthoritativeCustomerHandoff','K2Node_CallFunction_CodexNextCustomerReset']
for timer in timers:
 assert pin(timer,'in','FunctionName').value=='ResetCar'
for timer in timers:
 for peer in list(pin(timer,'in','execute').connected_pins):
  B.break_pins(peer,pin(timer,'in','execute').pin_id)
 for peer in list(pin(timer,'out','then').connected_pins):
  B.break_pins(pin(timer,'out','then').pin_id,peer)
end=pin('K2Node_VariableSet_78','out','then')
phase=pin('K2Node_VariableSet_CodexReportPhase2','in','execute')
if not end.connected_pins:B.connect_pins(end.pin_id,phase.pin_id)
B.compile_blueprint(bp)
