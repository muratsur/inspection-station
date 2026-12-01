"""Install a single front-axle brake tester in the non-lift lane."""
import json
import shutil
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
from editor_toolset.toolsets.object import ObjectTools as O

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
base='/Game/InspectionStation/'
carpath=base+'Blueprints/BP_InspectableCar'
hudpath=base+'UI/WBP_HUD'
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level(base+'Maps/Lvl_Garage')
car,hud=map(u.load_asset,(carpath,hudpath))
backup=root/'Saved/BrakeBay/Original'
backup.mkdir(parents=True,exist_ok=True)
for path,ext in [(carpath,'.uasset'),(hudpath,'.uasset'),(base+'Maps/Lvl_Garage','.umap')]:
    src=root/'Content'/(path[6:]+ext)
    if not (backup/src.name).exists():shutil.copy2(src,backup/src.name)

def compile_bp(bp):
    B.compile_blueprint(bp,True)
    assert 'ERROR' not in str(bp.get_editor_property('status')).upper(),bp.get_name()
def fn(bp,name,body):
    g=next((g for g in u.BlueprintEditorLibrary.list_graphs(bp) if g.get_name()==name),None) or B.add_function_graph(bp,name)
    src='(fn '+name+' () '+body+')'
    assert src.count('(')==src.count(')'),name
    B.write_graph_dsl(g,src)
    assert len(B.find_nodes(g,''))>1,name
def info(n):return B._get_node_info(n)
def pin(n,k,out=False):return next(p for p in (info(n).output_pins if out else info(n).input_pins) if p.name==k)
def match(g,pred):return next(n for n in B.find_nodes(g,'') if pred(n))
def after(g,n,func):
    start=pin(n,'then',True)
    links=list(start.connected_pins)
    if any(info(p.node).type_id.endswith('|'+func) for p in links):return
    call=B.create_node(g,'CallFunction|'+func,u.IntPoint(300,-600))
    for p in links:B.break_pins(start.pin_id,p)
    B.connect_pins(start.pin_id,pin(call,'execute').pin_id)
    for p in links:B.connect_pins(pin(call,'then',True).pin_id,p)
def get(n):return '(Variables|Default|Get'+n+')'
def put(n,v):return '(Variables|Default|Set'+n+' '+v+')'
def invoke(n):return '(CallFunction|'+n+')'
def eq(n,x):return '(== '+get(n)+' '+str(x)+')'
def both(*parts):return parts[0] if len(parts)==1 else '(and '+parts[0]+' '+both(*parts[1:])+')'
def choose(c,a,b):return '(Utilities|String|SelectString '+a+' '+b+' '+c+')'
def cat(*parts):return parts[0] if len(parts)==1 else '(Utilities|String|Append '+parts[0]+' '+cat(*parts[1:])+')'
q=json.dumps
def num(n):return '(Utilities|String|ToString(Integer) '+get(n)+')'
def within(v,low,high):return both('(> '+v+' '+str(low)+')','(< '+v+' '+str(high)+')')
fields={'BrakeStage':'int','BrakeClock':'float','BrakeWeakRight':'bool','BrakeAligned':'bool','BrakeHolding':'bool','BrakeLeftN':'int','BrakeRightN':'int','BrakeImbalance':'int','BrakeFailed':'bool','BrakeReportReady':'bool','BrakeSlip':'string'}
for name,kind in fields.items():
    if name not in B.list_variables(car):B.add_variable(car,name,kind)
compile_bp(car)
# Stage 0 ready, 1 running, 2 signed slip, 3 alignment error.
reset=''.join(put(n,'0') for n in ['BrakeStage','BrakeLeftN','BrakeRightN','BrakeImbalance'])+put('BrakeClock','0.0')+put('BrakeSlip','""')+put('BrakeHolding','false')+put('BrakeAligned','false')+put('BrakeFailed','false')
fn(car,'ResetBrakeCase',reset+put('BrakeWeakRight','(== (Math|Random|RandomIntegerInRange 0 3) 0)'))
parked=both(eq('Phase',1),eq('LaneX',150.0),'(not '+get('GameOver')+')','(not '+get('ShiftEnded')+')','(not '+get('CareerShopOpen')+')')
near='(< (Transformation|GetDistanceTo :OtherActor (Game|GetPlayerPawn :PlayerIndex 0)) 380.0)'
wheelmesh=get('CarMesh')
def hub(side):return '(Transformation|GetSocketLocation :self '+wheelmesh+' :InSocketName '+get('Bn'+side+'Wheel')+')'
aligned=both(within('(.x left)',59.0,107.0),within('(.x right)',193.0,241.0),within('(.y left)',296.0,326.0),within('(.y right)',296.0,326.0),within('(.z left)',27.0,48.0),within('(.z right)',27.0,48.0))
fn(car,'CheckBrakeAlignment','(bind left '+hub('FL')+') (bind right '+hub('FR')+') '+put('BrakeAligned',aligned))
fn(car,'StartBrakeRun','(if '+both(parked,near,'(or '+eq('BrakeStage',0)+' '+eq('BrakeStage',3)+')')+' '+invoke('CheckBrakeAlignment')+' (if '+get('BrakeAligned')+' '+put('BrakeClock','0.0')+put('BrakeStage','1')+' (elif '+eq('BrakeStage',3)+' '+put('BrakeStage','4')+' (else '+put('BrakeStage','3')+'))))')
forces=cat(q('FRONT AXLE   |   L '),num('BrakeLeftN'),q(' N     R '),num('BrakeRightN'),q(' N'))
imbalance='(/ (+ (* (- '+get('BrakeLeftN')+' '+get('BrakeRightN')+') 100) (/ '+get('BrakeLeftN')+' 2)) '+get('BrakeLeftN')+')'
finish=put('BrakeImbalance',imbalance)+put('BrakeFailed','(> '+get('BrakeImbalance')+' 30)')+put('BrakeSlip',cat(q('Brake slip   |   VIN '),get('TrueVIN'),q('   |   '),forces,q('   |   '),num('BrakeImbalance'),choose(get('BrakeFailed'),q('% imbalance - FAIL'),q('% imbalance - PASS'))))+put('BrakeStage','2')
def spin(bone):
    bn=get('Bn'+bone+'Wheel')
    rot='(Components|PoseableMesh|GetBoneRotationByName :self '+wheelmesh+' :BoneName '+bn+' :BoneSpace "ComponentSpace")'
    delta='(Math|Vector|RotatorFromAxisAndAngle (Math|Vector|MakeVector 0.0 1.0 0.0) (* dt (* speed 100.0)))'
    return '(Components|PoseableMesh|SetBoneRotationByName :self '+wheelmesh+' :BoneName '+bn+' :InRotation (Math|Rotator|CombineRotators '+rot+' '+delta+') :BoneSpace "ComponentSpace")'
roll='(for drum (Actor|GetAllActorsWithTag "BrakeDrum") (Transformation|AddActorLocalRotation :self drum :DeltaRotation (Math|Rotator|MakeRotator :Yaw (* dt (* speed -300.0)))))'
# Rise, loaded run, then brake both tires to rest. Forces are simulated game readings.
clock=get('BrakeClock')
sequence='(bind dt (Utilities|Time|GetWorldDeltaSeconds)) '+put('BrakeClock','(+ '+clock+' dt)')+' (bind speed (Math|Float|Clamp(Float) (select (< '+clock+' 1.0) (* '+clock+' 2.0) (- 4.0 '+clock+')) 0.0 1.0)) '+spin('FL')+spin('FR')+roll
sequence+=' (bind load (Math|Float|Clamp(Float) (- '+clock+' 1.6) 0.0 1.0)) '+put('BrakeLeftN','(Math|Float|Round (* load 3200.0))')+put('BrakeRightN','(Math|Float|Round (* load (select '+get('BrakeWeakRight')+' 1250.0 3100.0)))')+' (if (>= '+clock+' 4.0) '+finish+')'
fn(car,'TickBrakeRun','(if '+eq('BrakeStage',1)+' '+invoke('CheckBrakeAlignment')+' (if '+both(parked,get('BrakeAligned'))+' '+sequence+' (else '+put('BrakeStage','3')+put('BrakeLeftN','0')+put('BrakeRightN','0')+')))')
recenter='(bind dt (Utilities|Time|GetWorldDeltaSeconds)) (bind target (Math|Vector|MakeVector 150.0 460.0 0.0)) (bind pos (Transformation|GetActorLocation)) (Transformation|SetActorLocation :NewLocation (Math|Interpolation|VInterpTo pos target dt 2.0)) (Transformation|SetActorRotation :NewRotation (Math|Interpolation|RInterpTo (Transformation|GetActorRotation) (Math|Rotator|MakeRotator :Yaw -90.0) dt 5.0))'
fn(car,'CenterBrakeAxle','(if '+eq('BrakeStage',4)+' (if '+parked+' '+recenter+' '+invoke('CheckBrakeAlignment')+' (if '+get('BrakeAligned')+' '+put('BrakeClock','0.0')+put('BrakeStage','1')+') (else '+put('BrakeStage','0')+')))')
fn(car,'CheckBrakeReport','(if (or '+eq('BrakeStage',1)+' '+eq('BrakeStage',4)+') '+put('BrakeReportReady','false')+put('EvidenceNotice',q('Wait for the brake tester to stop before deciding.'))+' (else '+put('BrakeReportReady','true')+'))')
fn(car,'IssueBrakeHold','(if '+both(parked,near,eq('BrakeStage',2),get('BrakeFailed'))+' '+put('BrakeHolding','true')+' (CallFunction|Report :Accused false) '+put('BrakeHolding','false')+')')
heldmsg=cat(q('SAFETY HOLD   +50   |   '),get('BrakeSlip'))
fn(car,'FormatBrakeVerdict','(if '+get('BrakeHolding')+' '+put('LastMessage','(Utilities|Text|ToText(String) '+heldmsg+')')+' (elif '+both(eq('BrakeStage',2),get('BrakeFailed'),'(not '+get('LastGood')+')',eq('EvidenceReason',0))+' '+put('LastMessage','(Utilities|Text|ToText(String) "FAILED BRAKE TEST   |   Unsafe vehicle released or unsupported decision.   -100")')+'))')
compile_bp(car)
def hook(bp,graph,suffix,func):
    g=B.get_graph(bp,graph)
    after(g,match(g,lambda n:info(n).type_id.endswith('|'+suffix)),func)
hook(car,'ResetCar','ResetSecondaryInspection','ResetBrakeCase')
hook(car,'EventGraph','ParkAtSecondary','TickBrakeRun')
hook(car,'EventGraph','TickBrakeRun','CenterBrakeAxle')
# Reuse the existing report payout, progression and vehicle departure. A certified
# failed slip authorizes a hold; releasing a vehicle with a recorded failure is wrong.
report=B.get_graph(car,'Report')
head=match(report,lambda n:n.get_name().startswith('K2Node_FunctionEntry'))
after(report,head,'CheckBrakeReport')
guard=pin(match(report,lambda n:info(n).type_id.endswith('|CheckBrakeReport')),'then',True)
guardlinks=list(guard.connected_pins)
if not any(info(p.node).type_id.endswith('|Branch') for p in guardlinks):
    branch=B.create_node(report,'Utilities|FlowControl|Branch',u.IntPoint(100,-800))
    ready=B.create_node(report,'Variables|Default|GetBrakeReportReady',u.IntPoint(0,-900))
    for p in guardlinks:B.break_pins(guard.pin_id,p)
    B.connect_pins(guard.pin_id,pin(branch,'execute').pin_id)
    B.connect_pins(pin(ready,'BrakeReportReady',True).pin_id,pin(branch,'Condition').pin_id)
    for p in guardlinks:B.connect_pins(pin(branch,'then',True).pin_id,p)
pending=[head]
reachable={}
while pending:
    n=pending.pop()
    if n.get_name() in reachable:continue
    reachable[n.get_name()]=n
    pending.extend(l.node for p in info(n).output_pins if str(p.type_id).lower()=='exec' for l in p.connected_pins)
def active(suffix):
    found=[n for n in reachable.values() if info(n).type_id.endswith('|'+suffix)]
    assert len(found)==1,(suffix,[n.get_name() for n in found])
    return found[0]
last=active('SetLastGood')
original=pin(last,'LastGood').connected_pins[0]
if original.node.get_name()!='BrakeActiveDecisionResult':
    links=list(next(p for p in info(original.node).output_pins if p.pin_id==original.pin_id).connected_pins) if hasattr(original,'pin_id') else list(pin(original.node,'ReturnValue',True).connected_pins)
    def node(t):return B.create_node(report,t,u.IntPoint(0,-900))
    def src(n,k):return pin(n,k,True).pin_id
    def connect(s,n,k):B.connect_pins(s,pin(n,k).pin_id)
    def binary(t,a,b):
        n=node('Math|Boolean|'+t);connect(a,n,'A');connect(b,n,'B');return n
    def neg(a):
        n=node('Math|Boolean|NOTBoolean');connect(a,n,'A');return src(n,'ReturnValue')
    def read(n):return src(node('Variables|Default|Get'+n),n)
    entry=match(report,lambda n:n.get_name().startswith('K2Node_FunctionEntry'))
    # A non-empty slip and weak brake is the recorded fail. Stage 2 remains fixed until the next car.
    stage=node('Utilities|Operators|Equal(==)');connect(read('BrakeStage'),stage,'A');B.set_pin_value(pin(stage,'B').pin_id,'2')
    failed=binary('ANDBoolean',src(stage,'ReturnValue'),read('BrakeFailed'))
    missed=binary('ANDBoolean',src(failed,'ReturnValue'),neg(src(entry,'Accused')))
    for link in links:B.break_pins(original,link)
    valid=binary('ANDBoolean',original,neg(src(missed,'ReturnValue')))
    result=binary('ORBoolean',read('BrakeHolding'),src(valid,'ReturnValue'))
    result.rename('BrakeActiveDecisionResult')
    for link in links:B.connect_pins(src(result,'ReturnValue'),link)
after(report,active('DriverVerdictReaction'),'FormatBrakeVerdict')
compile_bp(car)

umg=u.get_default_object(u.UMGToolSet)
def existing(n):return u.find_object(None,hudpath+'.WBP_HUD:WidgetTree.'+n)
def edit(obj,properties):
    O.list_properties(obj);O.get_properties(obj,list(properties))
    assert O.set_properties(obj,json.dumps(properties))
def add_text(name,parent):
    w=next((w for w in umg.call_method('GetWidgets',(hud,)).widgets if str(w.widget_name)==name),None)
    if not w:w=umg.call_method('AddWidget',(hud,u.TextBlock,name,parent,-1))
    umg.call_method('ToggleWidgetAsVariable',(hud,w.widget,True))
    font=json.loads(O.get_properties(existing('ClipboardBody'),['font']))['font'];font['size']=17
    edit(w.widget,{'font':font,'autoWrapText':True,'visibility':'Collapsed','shadowOffset':{'x':1,'y':2},'shadowColorAndOpacity':{'r':0,'g':0,'b':0,'a':1}})
    return w
status=add_text('BrakeReadout',existing('RootCanvas'))
edit(status.slot,{'layoutData':{'offsets':{'left':28,'top':20,'right':610,'bottom':140},'anchors':{'minimum':{'x':0,'y':0},'maximum':{'x':0,'y':0}},'alignment':{'x':0,'y':0}},'zOrder':27})
add_text('FiledBrakeSlip',existing('ClipboardRows'))
for index,name in enumerate(['BrakeLeftGauge','BrakeRightGauge']):
    bar=next((w for w in umg.call_method('GetWidgets',(hud,)).widgets if str(w.widget_name)==name),None)
    if not bar:bar=umg.call_method('AddWidget',(hud,u.ProgressBar,name,existing('RootCanvas'),-1))
    umg.call_method('ToggleWidgetAsVariable',(hud,bar.widget,True))
    edit(bar.widget,{'visibility':'Collapsed','percent':0.0,'fillColorAndOpacity':{'r':.92,'g':.63,'b':.16,'a':1}})
    edit(bar.slot,{'layoutData':{'offsets':{'left':28+index*168,'top':53,'right':154,'bottom':10},'anchors':{'minimum':{'x':0,'y':0},'maximum':{'x':0,'y':0}},'alignment':{'x':0,'y':0}},'zOrder':27})
compile_bp(hud)
def field(n):return '(Class|BPInspectableCar|Get'+n+' :self car)'
def widget(n):return '(Variables|WBP_HUD|Get'+n+')'
def vis(n,v):return '(Widget|SetVisibility :self '+widget(n)+' :InVisibility "'+v+'")'
def label(n,v):return '(Widget|SetText(Text) :self '+widget(n)+' :InText (Utilities|Text|ToText(String) '+v+'))'
def key(k):return '(Game|Player|WasInputKeyJustPressed :self pc :Key "'+k+'")'
gate=both('(== '+field('LaneX')+' 150.0)','(== '+field('Phase')+' 1)','(not '+field('GameOver')+')','(not '+field('ShiftEnded')+')','(not '+field('CareerShopOpen')+')')
action=choose('(== stage 1)',cat(q('Testing front brakes   |   L '),'(Utilities|String|ToString(Integer) '+field('BrakeLeftN')+')',q(' N     R '),'(Utilities|String|ToString(Integer) '+field('BrakeRightN')+')',q(' N')),choose('(== stage 2)',cat(field('BrakeSlip'),choose(field('BrakeFailed'),q('   |   H   Safety hold'),q(''))),choose('(== stage 3)',q('Axle off center   |   Y   Reposition the SUV and retest.'),q('Y   Test front brakes   |   Hold vehicles with over 30% imbalance.'))))
body='(bind car (Actor|GetActorOfClass :ActorClass "'+carpath+'.BP_InspectableCar_C")) (bind pc (Game|GetPlayerController :PlayerIndex 0)) (bind stage '+field('BrakeStage')+')'
body+=' (if '+both(gate,'(< (Transformation|GetDistanceTo :self car :OtherActor (Game|GetPlayerPawn :PlayerIndex 0)) 380.0)','(not '+get('ClipboardOpen')+')')+' '+vis('BrakeReadout','HitTestInvisible')+label('BrakeReadout',choose('(== stage 4)',q('Driver centering the front axle...'),action))+' (if '+key('Y')+' (Class|BPInspectableCar|StartBrakeRun :self car)) (if '+key('H')+' (Class|BPInspectableCar|IssueBrakeHold :self car)) (else '+vis('BrakeReadout','Collapsed')+'))'
body+=' (if '+both(get('ClipboardOpen'),gate,'(== stage 2)')+' '+vis('FiledBrakeSlip','HitTestInvisible')+label('FiledBrakeSlip',field('BrakeSlip'))+' (else '+vis('FiledBrakeSlip','Collapsed')+'))'
for gauge,force in [('BrakeLeftGauge','BrakeLeftN'),('BrakeRightGauge','BrakeRightN')]:
    active=both(gate,'(== stage 1)','(not '+get('ClipboardOpen')+')','(< (Transformation|GetDistanceTo :self car :OtherActor (Game|GetPlayerPawn :PlayerIndex 0)) 380.0)')
    body+=' (if '+active+' '+vis(gauge,'HitTestInvisible')+' (Progress|SetPercent :self '+widget(gauge)+' :InPercent (* '+field(force)+' 0.00025)) (else '+vis(gauge,'Collapsed')+'))'
fn(hud,'UpdateBrakeReadout',body)
compile_bp(hud)
hook(hud,'EventGraph','UpdateSecondaryDispatch','UpdateBrakeReadout')
compile_bp(hud)

actors=u.get_editor_subsystem(u.EditorActorSubsystem)
existing_actors={a.get_actor_label():a for a in actors.get_all_level_actors()}
metal=u.load_asset('/Game/Tire_Repair_Shop/Materials/Instances/MI_MetalSheet')
def part(name,shape,loc,scale,rot=None,movable=False,material=None):
    a=existing_actors.get(name) or actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*loc))
    a.modify();a.set_actor_label(name)
    m=a.static_mesh_component
    m.set_mobility(u.ComponentMobility.MOVABLE if movable else u.ComponentMobility.STATIC)
    m.set_static_mesh(u.load_asset('/Engine/BasicShapes/'+shape))
    m.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    if material:m.set_material(0,material)
    a.set_actor_location_and_rotation(u.Vector(*loc),rot or u.Rotator(),False,True)
    a.set_actor_scale3d(u.Vector(*scale))
    return a
for side,x in [('L',83),('R',217)]:
    part('BrakeDeck'+side,'Cube',(x,311,.35),(.56,.64,.005),material=metal)
    for i,y in enumerate([295,327]):
        name='BrakeDrum'+side+str(i)
        drum=part(name,'Cylinder',(x,y,-9.4),(.25,.25,.51),u.Rotator(pitch=90),True,metal)
        drum.tags=[u.Name('BrakeDrum')]
        mark=part(name+'Stripe','Cube',(x,y,3.1),(.49,.019,.008),movable=True)
        mark.attach_to_actor(drum,u.Name(''),*[u.AttachmentRule.KEEP_WORLD]*3,False)
    for edge in [-1,1]:
        part('BrakeRail'+side+str(edge),'Cube',(x+edge*28,311,.85),(.028,.65,.012))
for bp in (car,hud):assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
assert level.save_current_level()
print('BRAKE_BAY_SAVED')
