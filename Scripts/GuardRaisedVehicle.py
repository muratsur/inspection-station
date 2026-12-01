"""Keep the normal verdict flow pending until the service lift returns home."""
import unreal as u
import shutil
from pathlib import Path
from editor_toolset.toolsets.blueprint import BlueprintTools as B
root=Path(__file__).resolve().parents[1]
src=root/'Content/InspectionStation/Blueprints/BP_InspectableCar.uasset'
backup=root/'Saved/ServiceLift/Original'/src.name
if not backup.exists():shutil.copy2(src,backup)
bp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
if 'LiftReleaseReady' not in B.list_variables(bp):B.add_variable(bp,'LiftReleaseReady','bool')
B.compile_blueprint(bp,True)
graph=B.get_graph(bp,'CheckLiftRelease') or B.add_function_graph(bp,'CheckLiftRelease')
B.write_graph_dsl(graph,'''(fn CheckLiftRelease ()
  (bind pos (Transformation|GetActorLocation))
  (Variables|Default|SetLiftReleaseReady true)
  (if (and (== (Variables|Default|GetPhase) 1) (and (> (.x pos) 420.0) (< (.x pos) 480.0)))
    (bind lift (Actor|GetActorOfClass :ActorClass "/Game/InspectionStation/BP_BayLift.BP_BayLift_C"))
    (if (> (Class|BPBayLift|GetCarriageHeight :self lift) 0.01)
      (Variables|Default|SetLiftReleaseReady false)
      (Variables|Default|SetEvidenceNotice "Lower the service lift before releasing the vehicle."))))''')
assert len(B.find_nodes(graph,''))>8
g=B.get_graph(bp,'Report')
entry=next(n for n in B.find_nodes(g,'') if n.get_name().startswith('K2Node_FunctionEntry'))
def pin(n,name,out=False):
    return next(p for p in (B._get_node_info(n).output_pins if out else B._get_node_info(n).input_pins) if p.name==name)
out=pin(entry,'then',True)
links=list(out.connected_pins)
if not any(B._get_node_info(p.node).type_id.endswith('|CheckLiftRelease') for p in links):
    def node(t,x):return B.create_node(g,t,u.IntPoint(x,-200))
    check=node('CallFunction|CheckLiftRelease',100)
    branch=node('Utilities|FlowControl|Branch',450)
    ready=node('Variables|Default|GetLiftReleaseReady',180)
    for p in links:B.break_pins(out.pin_id,p)
    B.connect_pins(out.pin_id,pin(check,'execute').pin_id)
    B.connect_pins(pin(check,'then',True).pin_id,pin(branch,'execute').pin_id)
    B.connect_pins(pin(ready,'LiftReleaseReady',True).pin_id,pin(branch,'Condition').pin_id)
    for p in links:B.connect_pins(pin(branch,'then',True).pin_id,p)
B.compile_blueprint(bp,True)
assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
print('LIFT_RELEASE_SAVED')
