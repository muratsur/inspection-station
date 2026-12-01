"""Install the secondary inspection stop and workshop records into the garage Blueprints."""
import json
import ast
import shutil
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
from editor_toolset.toolsets.object import ObjectTools as O

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
base = '/Game/InspectionStation/'
car_path = base + 'Blueprints/BP_InspectableCar'
hud_path = base + 'UI/WBP_HUD'
lift_path = base + 'BP_BayLift'
car, hud, lift = map(u.load_asset, (car_path, hud_path, lift_path))
backup = root / 'Saved/SecondaryInspection/Original'
backup.mkdir(parents=True, exist_ok=True)
for path in (car_path, hud_path, lift_path):
    src = root / 'Content' / (path[6:] + '.uasset')
    if not (backup / src.name).exists():
        shutil.copy2(src, backup / src.name)

def compile_bp(bp):
    B.compile_blueprint(bp, True)
    assert 'ERROR' not in str(bp.get_editor_property('status')).upper(), bp.get_name()

def write(bp, name, body):
    graph = B.get_graph(bp, name) or B.add_function_graph(bp, name)
    src = '(fn ' + name + ' () ' + body + ')'
    assert src.count('(') == src.count(')'), name
    B.write_graph_dsl(graph, src)
    assert len(B.find_nodes(graph, '')) > 1, name

def info(node):
    return B._get_node_info(node)

def pin(node, name, output=False):
    return next(p for p in (info(node).output_pins if output else info(node).input_pins) if p.name == name)

def hook(bp, graph_name, predicate, func, gate=None):
    graph = B.get_graph(bp, graph_name)
    source = next(n for n in B.find_nodes(graph, '') if predicate(n))
    start = pin(source, 'then', True)
    links = list(start.connected_pins)
    if any(info(p.node).type_id.endswith('|' + func) for p in links):
        return
    node = B.create_node(graph, 'CallFunction|' + func, u.IntPoint(40, -420))
    for p in links:
        B.break_pins(start.pin_id, p)
    B.connect_pins(start.pin_id, pin(node,'execute').pin_id)
    end = pin(node,'then',True)
    if gate:
        branch = B.create_node(graph,'Utilities|FlowControl|Branch',u.IntPoint(310,-420))
        value = B.create_node(graph,'Variables|Default|Get' + gate,u.IntPoint(60,-530))
        B.connect_pins(end.pin_id,pin(branch,'execute').pin_id)
        B.connect_pins(pin(value,gate,True).pin_id,pin(branch,'Condition').pin_id)
        end = pin(branch,'then',True)
    for p in links:
        B.connect_pins(end.pin_id,p)

def entry(n):
    return n.get_name().startswith('K2Node_FunctionEntry')

for name, kind in [('SecondaryStage','int'), ('WorkshopCopyError','bool'), ('OriginalOrder','string'), ('SecondaryVerdictReady','bool'), ('SecondaryDoorAccess','bool')]:
    if name not in B.list_variables(car):
        B.add_variable(car,name,kind)
compile_bp(car)
write(car,'ResetSecondaryInspection','''
 (Variables|Default|SetSecondaryStage 0)
 (Variables|Default|SetOriginalOrder "")
 (Variables|Default|SetWorkshopCopyError (== (Math|Random|RandomIntegerInRange 0 1) 0))''')
write(car,'ReferToSecondary','''
 (if (and (== (Variables|Default|GetSecondaryStage) 0) (and (== (Variables|Default|GetPhase) 1) (Variables|Default|GetUnderbodyCase)))
   (CallFunction|CheckLiftRelease)
   (if (Variables|Default|GetLiftReleaseReady)
     (Variables|Default|SetSecondaryStage 1)
     (Variables|Default|SetDepartTimer 0.01)
     (Variables|Default|SetWP 0)
     (Variables|Default|SetPhase 2)))''')
write(car,'ParkAtSecondary','''
 (bind inspector (Transformation|GetActorLocation :self (Game|GetPlayerPawn :PlayerIndex 0)))
 (Variables|Default|SetSecondaryDoorAccess (or (> (Variables|Default|GetSecondaryStage) 0)
   (and (> (.y inspector) 705.0) (and (< (.y inspector) 1600.0) (and (> (.x inspector) 300.0) (< (.x inspector) 650.0))))))
 (if (and (== (Variables|Default|GetSecondaryStage) 3) (== (Variables|Default|GetPhase) 2))
   (Variables|Default|SetWP 2))
 (if (and (== (Variables|Default|GetSecondaryStage) 1) (> (.y (Transformation|GetActorLocation)) 1230.0))
   (Variables|Default|SetSecondaryStage 2)
   (Variables|Default|SetDepartTimer 0.0)
   (Variables|Default|SetPhase 1))''')
write(car,'RequestOriginalOrder','''
 (if (and (== (Variables|Default|GetSecondaryStage) 2) (< (Transformation|GetDistanceTo :OtherActor (Game|GetPlayerPawn :PlayerIndex 0)) 450.0))
   (if (and (== (Variables|Default|GetAnomalyType) 2) (Variables|Default|GetWorkshopCopyError))
     (Variables|Default|SetOriginalOrder (Utilities|String|Append "West Bay original | Exhaust hanger repaired on VIN " (Utilities|String|Append (Variables|Default|GetTrueVIN) ". Dispatch confirms the clerk attached another customer's copy.")))
     (Variables|Default|SetAnomalyType 0)
     (Variables|Default|SetHasContraband false)
     (else (Variables|Default|SetOriginalOrder (Utilities|String|Append "West Bay original | Exhaust hanger replacement only. Vehicle serviced: " (Variables|Default|GetReceiptVIN)))))
   (Variables|Default|SetSecondaryStage 3))''')
write(car,'CheckSecondaryVerdict','''
 (Variables|Default|SetSecondaryVerdictReady (and (== (Variables|Default|GetPhase) 1) (or (== (Variables|Default|GetSecondaryStage) 0) (== (Variables|Default|GetSecondaryStage) 3))))
 (if (== (Variables|Default|GetSecondaryStage) 2) (Variables|Default|SetEvidenceNotice "Request the original workshop order before deciding this referral."))''')
compile_bp(car)
hook(car,'ResetCar',entry,'ResetSecondaryInspection')
hook(car,'EventGraph',lambda n:info(n).type_id.endswith('|EventTick'),'ParkAtSecondary')
hook(car,'Report',entry,'CheckSecondaryVerdict','SecondaryVerdictReady')
event=B.get_graph(car,'EventGraph')
selector=next(n for n in B.find_nodes(event,'') if n.get_name()=='K2Node_Select_625')
door_input=pin(selector,'Index')
source=door_input.connected_pins[0]
if not info(source.node).type_id.endswith('|ORBoolean'):
    either=B.create_node(event,'Math|Boolean|ORBoolean',u.IntPoint(6700,350))
    access=B.create_node(event,'Variables|Default|GetSecondaryDoorAccess',u.IntPoint(6440,520))
    B.break_pins(source,door_input.pin_id)
    B.connect_pins(source,pin(either,'A').pin_id)
    B.connect_pins(pin(access,'SecondaryDoorAccess',True).pin_id,pin(either,'B').pin_id)
    B.connect_pins(pin(either,'ReturnValue',True).pin_id,door_input.pin_id)
compile_bp(car)
# Restrict the existing lift linkage to cars standing inside the service bay.
graph = B.get_graph(lift,'UpdateServiceLift')
src = B.read_graph_dsl(graph)
if '1030' not in src and '650.0' not in src:
    lift_builder = ast.parse((root/'Scripts/RepairServiceLift.py').read_text(encoding='utf-8-sig'))
    authored = next(ast.literal_eval(n.value) for n in lift_builder.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='dsl')
    condition = '(< (.x pos) 480.0)'
    assert authored.count(condition)==1
    B.write_graph_dsl(graph,authored.replace(condition,'(and '+condition+' (< (.y pos) 650.0))'))
compile_bp(lift)

umg = u.get_default_object(u.UMGToolSet)
def existing(name):
    return u.find_object(None,hud_path+'.WBP_HUD:WidgetTree.'+name)
def edit(obj,values):
    O.list_properties(obj)
    O.get_properties(obj,list(values))
    assert O.set_properties(obj,json.dumps(values))
widget = next((w for w in umg.call_method('GetWidgets',(hud,)).widgets if str(w.widget_name)=='SecondaryDispatch'),None)
if not widget:
    widget=umg.call_method('AddWidget',(hud,u.TextBlock,'SecondaryDispatch',existing('RootCanvas'),-1))
umg.call_method('ToggleWidgetAsVariable',(hud,widget.widget,True))
font=json.loads(O.get_properties(existing('ClipboardBody'),['font']))['font']
font['size']=17
edit(widget.widget,{'font':font,'autoWrapText':True,'visibility':'Collapsed','shadowOffset':{'x':1,'y':2},'shadowColorAndOpacity':{'r':0,'g':0,'b':0,'a':1}})
edit(widget.slot,{'layoutData':{'offsets':{'left':28,'top':20,'right':530,'bottom':130},'anchors':{'minimum':{'x':0,'y':0},'maximum':{'x':0,'y':0}},'alignment':{'x':0,'y':0}},'zOrder':27})
compile_bp(hud)
textwidget='(Variables|WBP_HUD|GetSecondaryDispatch)'
visible='(Widget|SetVisibility :self '+textwidget+' :InVisibility "HitTestInvisible")'
hidden='(Widget|SetVisibility :self '+textwidget+' :InVisibility "Collapsed")'
def label(expr):
    return '(Widget|SetText(Text) :self '+textwidget+' :InText (Utilities|Text|ToText(String) '+expr+'))'
def message(s):
    return label(json.dumps(s))
def key(k):
    return '(Game|Player|WasInputKeyJustPressed :self pc :Key "'+k+'")'
def field(n):
    return '(Class|BPInspectableCar|Get'+n+' :self car)'
near='(< (Transformation|GetDistanceTo :self car :OtherActor (Game|GetPlayerPawn :PlayerIndex 0)) 450.0)'
body='(bind car (Actor|GetActorOfClass :ActorClass "'+car_path+'.BP_InspectableCar_C")) (bind pc (Game|GetPlayerController :PlayerIndex 0)) '
body+='(bind stage '+field('SecondaryStage')+') (if (and '+field('UnderbodyCase')+' (and (not '+field('GameOver')+') (not '+field('ShiftEnded')+'))) '
body+='(if (and (== stage 0) (and '+near+' (== '+field('Phase')+' 1))) '+visible+message('B   Refer to secondary inspection')+' (if '+key('B')+' (Class|BPInspectableCar|ReferToSecondary :self car)) '
body+='(elif (== stage 1) '+visible+message('Secondary inspection   |   Stand clear while the SUV reverses, then follow it outside.')+' '
body+='(elif (== stage 2) '+visible+label('(Utilities|String|SelectString "K   Request original workshop order" "Secondary inspection   |   Approach the SUV outside." '+near+')')+' (if '+key('K')+' (Class|BPInspectableCar|RequestOriginalOrder :self car)) '
body+='(elif (and (== stage 3) (== '+field('Phase')+' 1)) '+visible+label(field('OriginalOrder'))+' (else '+hidden+'))))) (else '+hidden+'))'
write(hud,'UpdateSecondaryDispatch',body)
compile_bp(hud)
hook(hud,'EventGraph',lambda n:info(n).type_id.endswith('|UpdateWorkshopReceipt'),'UpdateSecondaryDispatch')
for bp in (lift,car,hud):
    compile_bp(bp)
for bp in (lift,car,hud):
    assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
print('SECONDARY_BUILD_SAVED')

