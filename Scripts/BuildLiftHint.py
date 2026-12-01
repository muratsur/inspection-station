import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
hud=u.load_asset('/Game/InspectionStation/UI/WBP_HUD')
# Cargo inspection owns this line when the hatch is being examined.
# It resets visibility every HUD update before the lift hint runs.
graph=B.get_graph(hud,'UpdateCargoInspection')
original=B.read_graph_dsl(graph)
assert 'WellPrompt' in original
name='ShowServiceLiftHint'
g=next((g for g in u.BlueprintEditorLibrary.list_graphs(hud) if g.get_name()==name),None) or B.add_function_graph(hud,name)
dsl="""(fn ShowServiceLiftHint ()
 (bind car (Actor|GetActorOfClass :ActorClass "/Game/InspectionStation/Blueprints/BP_InspectableCar.BP_InspectableCar_C"))
 (bind lift (Actor|GetActorOfClass :ActorClass "/Game/InspectionStation/BP_BayLift.BP_BayLift_C"))
 (bind pos (Transformation|GetActorLocation :self car))
 (if (and (== (Class|BPInspectableCar|GetPhase :self car) 1)
      (and (> (.x pos) 420.0) (and (< (.x pos) 480.0)
      (and (not (Variables|Default|GetClipboardOpen)) (and (not (Variables|Default|GetInterviewOpen))
      (and (not (Class|BPInspectableCar|GetCareerShopOpen :self car))
      (and (not (Class|BPInspectableCar|GetOpenRD :self car)) (< (Math|Vector|Distance(Vector) (Transformation|GetActorLocation :self (Game|GetPlayerPawn :PlayerIndex 0)) (Transformation|GetActorLocation :self lift)) 550.0))))))))
    (Widget|SetText(Text) :self (Variables|WBP_HUD|GetWellPrompt) :InText (Utilities|Text|ToText(String) (Utilities|String|SelectString "G  Lower vehicle" "G  Raise vehicle" (Class|BPBayLift|GetRaised :self lift))))
    (Widget|SetVisibility :self (Variables|WBP_HUD|GetWellPrompt) :InVisibility "HitTestInvisible")))"""
assert dsl.count('(')==dsl.count(')')
B.write_graph_dsl(g,dsl)
assert len(B.find_nodes(g,''))>15
B.compile_blueprint(hud,True)
g=B.get_graph(hud,'EventGraph')
src=next(n for n in B.find_nodes(g,'') if B._get_node_info(n).type_id.endswith('|UpdateCargoInspection'))
out=next(p for p in B._get_node_info(src).output_pins if p.name=='then')
links=list(out.connected_pins)
if not any(B._get_node_info(p.node).type_id.endswith('|'+name) for p in links):
    call=B.create_node(g,'CallFunction|'+name,u.IntPoint(520,760))
    info=B._get_node_info(call)
    for p in links:B.break_pins(out.pin_id,p)
    B.connect_pins(out.pin_id,next(p.pin_id for p in info.input_pins if p.name=='execute'))
    for p in links:B.connect_pins(next(p.pin_id for p in info.output_pins if p.name=='then'),p)
B.compile_blueprint(hud,True)
assert 'ERROR' not in str(hud.get_editor_property('status')).upper()
assert u.EditorAssetLibrary.save_loaded_asset(hud,False)
print('LIFT_HINT_SAVED')
