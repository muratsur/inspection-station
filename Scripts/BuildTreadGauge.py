"""Build the handheld tread gauge and preserve a case through a roller-to-lift transfer."""
import json
import shutil
import sys
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
from editor_toolset.toolsets.object import ObjectTools as O
sys.path.insert(0,str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Scripts'))
from tread_geometry import MIDDLE,RADIUS

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
carpath='/Game/InspectionStation/Blueprints/BP_InspectableCar'
hudpath='/Game/InspectionStation/UI/WBP_HUD'
playerpath='/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'
car,hud,player=map(u.load_asset,(carpath,hudpath,playerpath))
backup=root/'Saved/TreadGauge/Original'
backup.mkdir(parents=True,exist_ok=True)
for path in (carpath,hudpath,playerpath):
    src=root/'Content'/(path[6:]+'.uasset')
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
def match(g,suffix):return next(n for n in B.find_nodes(g,'') if info(n).type_id.endswith('|'+suffix))
def hook(g,n,name):
    start=pin(n,'then',True)
    links=list(start.connected_pins)
    if any(info(p.node).type_id.endswith('|'+name) for p in links):return
    call=B.create_node(g,'CallFunction|'+name,u.IntPoint(20,-700))
    for p in links:B.break_pins(start.pin_id,p)
    B.connect_pins(start.pin_id,pin(call,'execute').pin_id)
    for p in links:B.connect_pins(pin(call,'then',True).pin_id,p)
def after(bp,g,n,f):
    g=B.get_graph(bp,g);hook(g,match(g,n),f)
def g(n):return '(Variables|Default|Get'+n+')'
def setv(n,v):return '(Variables|Default|Set'+n+' '+str(v)+')'
def eq(n,v):return '(== '+g(n)+' '+str(v)+')'
def AND(*p):return p[0] if len(p)==1 else '(and '+p[0]+' '+AND(*p[1:])+')'
def OR(*p):return p[0] if len(p)==1 else '(or '+p[0]+' '+OR(*p[1:])+')'
def rng(v,l,h):return AND('(> '+v+' '+str(l)+')','(< '+v+' '+str(h)+')')
def call(n):return '(CallFunction|'+n+')'
def cat(*p):return p[0] if len(p)==1 else '(Utilities|String|Append '+p[0]+' '+cat(*p[1:])+')'
def choose(c,a,b):return '(Utilities|String|SelectString '+a+' '+b+' '+c+')'
def num(n):return '(Utilities|String|ToString(Integer) '+g(n)+')'
q=json.dumps
ui_only=globals().get('TREAD_UI_ONLY',False)
if not ui_only:
    for bp,fields in [(car,{'TreadRoute':'int','TreadY':'float','TreadEquipped':'bool','TreadZone':'int','TreadWorn':'bool','TreadOuter':'int','TreadCenter':'int','TreadInner':'int','TreadFiled':'bool','TreadFailed':'bool','TreadHolding':'bool','TreadSlip':'string','TreadExitDoor':'bool'}),(hud,{'GaugeShown':'bool'})]:
        for n,t in fields.items():
            if n not in B.list_variables(bp):B.add_variable(bp,n,t)
        # The HUD still holds call nodes to the car functions recreated below, so it
        # cannot compile until UpdateTreadGauge is rewritten at the end of the script.
        if bp is car:compile_bp(bp)

    reset=''.join(setv(n,0) for n in ('TreadRoute','TreadZone','TreadOuter','TreadCenter','TreadInner'))+''.join(setv(n,'false') for n in ('TreadEquipped','TreadFiled','TreadFailed','TreadHolding','TreadExitDoor'))
    fn(car,'ResetTreadCase',reset+setv('TreadSlip','""')+setv('TreadWorn','(== (Math|Random|RandomIntegerInRange 0 3) 0)'))
    parked=AND(eq('Phase',1),'(not '+g('GameOver')+')','(not '+g('ShiftEnded')+')','(not '+g('CareerShopOpen')+')')
    near='(< (Transformation|GetDistanceTo :OtherActor (Game|GetPlayerPawn 0)) 390.0)'
    fn(car,'TransferToTreadLift','(if '+AND(parked,near,eq('LaneX','150.0'),eq('BrakeStage',2),eq('TreadRoute',0))+' '+setv('TreadY','460.0')+setv('TreadRoute',1)+')')
    # Reverse straight through the exit, change lanes only beyond the door, then
    # drive straight into the lift. Keep the parked case phase to retain its photos.
    y=g('TreadY')
    vec=lambda x,y,z:'(Math|Vector|MakeVector '+x+' '+y+' '+z+')'
    step='(Math|Float|Clamp(Float) (Utilities|Time|GetWorldDeltaSeconds) 0.0 0.08)'
    reverse=eq('TreadRoute',1)
    travel=AND('(> '+g('TreadRoute')+' 0)',parked)
    pos='(Transformation|GetActorLocation)'
    body='(bind pos '+pos+') (bind person (Transformation|GetActorLocation :self (Game|GetPlayerPawn 0))) (bind dy (- (.y person) (.y pos))) (bind dx (- (.x person) (.x pos)))'
    blocked=AND(rng('dx',-120.0,120.0),'(select '+reverse+' '+rng('dy',0.0,320.0)+' '+rng('dy',-320.0,0.0)+')')
    body+=' (if '+travel+' '+setv('TreadExitDoor','true')+setv('SecondaryDoorAccess','true')+' (if (not '+blocked+') (bind advance (* '+step+' 175.0)) '+setv('TreadY','(Math|Float|Clamp(Float) (+ '+y+' (select '+reverse+' advance (- 0.0 advance))) 460.0 1900.0)')+' (bind t (Math|Float|Clamp(Float) (/ (- '+y+' 1250.0) 600.0) 0.0 1.0)) (bind tx (select '+reverse+' (+ 150.0 (* 300.0 (* (* t t) (- 3.0 (* 2.0 t))))) 450.0)) (bind next '+vec('tx',y,'0.0')+') (bind distance (Math|Vector|Distance(Vector) pos next)) (if (> distance 0.01) (Transformation|SetActorRotation :NewRotation (Math|Rotator|FindLookAtRotation :Start (select '+reverse+' next pos) :Target (select '+reverse+' pos next))) (Transformation|SetActorLocation :NewLocation next)'
    for wheel in ('FL','FR','RL','RR'):
        mesh=g('CarMesh');bone=g('Bn'+wheel+'Wheel')
        old='(Components|PoseableMesh|GetBoneRotationByName :self '+mesh+' :BoneName '+bone+' :BoneSpace "ComponentSpace")'
        delta='(Math|Vector|RotatorFromAxisAndAngle '+vec('0.0','1.0','0.0')+' (* distance (select '+reverse+' -1.59 1.59)))'
        body+=' (Components|PoseableMesh|SetBoneRotationByName :self '+mesh+' :BoneName '+bone+' :InRotation (Math|Rotator|CombineRotators '+old+' '+delta+') :BoneSpace "ComponentSpace")'
    body+=') (if (>= '+y+' 1900.0) '+setv('TreadRoute',2)+') (if '+AND(eq('TreadRoute',2),'(<= '+y+' 460.0)')+' '+setv('LaneX','450.0')+setv('BayLoc',vec('450.0','460.0','0.0'))+setv('TreadRoute',0)+setv('TreadExitDoor','false')+')))'
    fn(car,'DriveToTreadLift',body)
    fn(car,'GuardTreadTransfer','(if (> '+g('TreadRoute')+' 0) '+setv('BrakeReportReady','false')+setv('EvidenceNotice',q('Wait until the SUV parks on the lift.'))+')')
    lift=AND(parked,eq('TreadRoute',0),eq('LaneX','450.0'),rng('(.y '+pos+')',440.0,480.0),'(> (.z '+pos+') 198.0)')
    fn(car,'EquipTreadGauge','(if '+AND(lift,near)+' '+setv('TreadEquipped','(not '+g('TreadEquipped')+')')+')')
    # Intersect the sight line with the bottom of the raised tire. Only the small
    # tread patch accepts a measurement; the visible sidewall does not.
    cam='(Game|GetPlayerCameraManager 0)'
    aim='(bind eye (Camera|GetCameraLocation :self '+cam+')) (bind look (Math|Vector|GetForwardVector (Camera|GetCameraRotation :self '+cam+'))) (bind hub (Transformation|GetSocketLocation :self '+g('CarMesh')+' :InSocketName '+g('BnFRWheel')+'))'
    aim+=' (if (> (.z look) 0.05) (bind dist (/ (- (- (.z hub) (select '+eq('VariantIdx',1)+' %.2f %.2f))'%(RADIUS[1],RADIUS[2])+' (.z eye)) (.z look))) (bind x (- (+ (.x eye) (* dist (.x look))) (.x hub))) (bind y (- (+ (.y eye) (* dist (.y look))) (.y hub))) (if '+AND(rng('dist',0.0,155.0),rng('x',round(MIDDLE-12.5,2),round(MIDDLE+12.5,2)),rng('y',-15.0,15.0))+' '+setv('TreadZone','(select (> x %.2f) 1 (select (< x %.2f) 3 2))'%(MIDDLE+4,MIDDLE-4))+'))'
    fn(car,'AimTreadGauge',setv('TreadZone',0)+'(if '+AND(lift,near)+' (if '+g('TreadEquipped')+' '+aim+') (else '+setv('TreadEquipped','false')+'))')
    def reading(n):return choose(eq(n,0),q('--'),num(n))
    slip=cat(q('FRONT RIGHT  |  VIN '),g('TrueVIN'),q('   Outer '),reading('TreadOuter'),q('   Center '),reading('TreadCenter'),q('   Inner '),reading('TreadInner'),q(' mm'),choose(g('TreadFiled'),choose(g('TreadFailed'),q('   FAIL'),q('   PASS')),q('   Partial')))
    fn(car,'MeasureTread',call('AimTreadGauge')+' (if (> '+g('TreadZone')+' 0) (if '+eq('TreadZone',1)+' '+setv('TreadOuter',6)+' (elif '+eq('TreadZone',2)+' '+setv('TreadCenter',5)+' (else '+setv('TreadInner','(select '+g('TreadWorn')+' 1 5)')+'))) '+setv('TreadFiled',AND('(> '+g('TreadOuter')+' 0)','(> '+g('TreadCenter')+' 0)','(> '+g('TreadInner')+' 0)'))+setv('TreadFailed',AND(g('TreadFiled'),'(< '+g('TreadInner')+' 2)'))+setv('TreadSlip',slip)+')')
    fn(car,'HoldForTread','(if '+AND(parked,near,g('TreadFailed'),eq('TreadRoute',0))+' '+call('CheckLiftRelease')+' (if '+g('LiftReleaseReady')+' '+setv('TreadHolding','true')+setv('BrakeHolding','true')+' (CallFunction|Report :Accused false) '+setv('BrakeHolding','false')+setv('TreadHolding','false')+'))')
    fn(car,'FormatTreadVerdict','(if '+g('TreadHolding')+' '+setv('LastMessage','(Utilities|Text|ToText(String) '+cat(q('SAFETY HOLD   +50   |   '),g('TreadSlip'))+')')+' (elif '+AND(g('TreadFailed'),'(not '+g('LastGood')+')')+' '+setv('LastMessage','(Utilities|Text|ToText(String) '+cat(q('INCORRECT DECISION   -100   |   '),g('TreadSlip'))+')')+'))')
    compile_bp(car)
    after(car,'ResetCar','ResetBrakeCase','ResetTreadCase')
    after(car,'EventGraph','ParkAtSecondary','DriveToTreadLift')
    after(car,'EventGraph','DriveToTreadLift','AimTreadGauge')
    report=B.get_graph(car,'Report')
    after(car,'Report','CheckBrakeReport','GuardTreadTransfer')
    pending=[next(n for n in B.find_nodes(report,'') if n.get_name().startswith('K2Node_FunctionEntry'))]
    seen=set()
    while pending:
        n=pending.pop()
        if n.get_name() in seen:continue
        seen.add(n.get_name())
        if info(n).type_id.endswith('|FormatBrakeVerdict'):
            hook(report,n,'FormatTreadVerdict');break
        pending.extend(l.node for p in info(n).output_pins if str(p.type_id).lower()=='exec' for l in p.connected_pins)
    else:raise RuntimeError('Active report formatter missing')
    # Merge a filed tire failure into the active missed-safety-hold decision.
    active=next(n for n in B.find_nodes(report,'') if n.get_name()=='BrakeActiveDecisionResult')
    def upstream(n,k):return pin(n,k).connected_pins[0].node
    valid=upstream(active,'B');missed=upstream(upstream(valid,'B'),'A')
    def or_input(graph,target,name,variable):
        inp=pin(target,name);old=inp.connected_pins[0]
        if any(info(p.node).type_id.endswith('|Get'+variable) for p in info(old.node).input_pins for p in p.connected_pins):return
        either=B.create_node(graph,'Math|Boolean|ORBoolean',u.IntPoint(170,-600))
        v=B.create_node(graph,'Variables|Default|Get'+variable,u.IntPoint(10,-600))
        B.break_pins(old,inp.pin_id);B.connect_pins(old,pin(either,'A').pin_id)
        B.connect_pins(pin(v,variable,True).pin_id,pin(either,'B').pin_id)
        B.connect_pins(pin(either,'ReturnValue',True).pin_id,inp.pin_id)
    or_input(report,missed,'A','TreadFailed')
    event=B.get_graph(car,'EventGraph')
    exitmove=next(n for n in B.find_nodes(event,'') if n.get_name()=='K2Node_CallFunction_6683')
    or_input(event,upstream(upstream(upstream(exitmove,'NewLocation'),'Target'),'Z'),'Index','TreadExitDoor')
    compile_bp(car)

    # Model a pocket plunger gauge on the first-person camera.
    sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib=u.SubobjectDataBlueprintFunctionLibrary
    handles={str(lib.get_variable_name(lib.get_data(h))):h for h in sub.k2_gather_subobject_data_for_blueprint(player)}
    camera=next((n for n in handles if isinstance(lib.get_object(lib.get_data(handles[n])),u.CameraComponent)),None)
    assert camera, list(handles)
    steel=u.load_asset('/Game/InspectionStation/Compartment/M_BrushedFastener')
    rubber=u.load_asset('/Game/InspectionStation/Compartment/M_CargoLiner')
    parts=[('GaugeGrip',(29,10,-8),(2.2,1.3,6.5),rubber),('GaugeStem',(29,10,-3.8),(.65,.65,3.4),steel),('GaugeFoot',(29,10,-2.3),(.9,3.1,.5),steel),('GaugeProbe',(29,10,-1.6),(.28,.28,1.4),steel)]
    for name,loc,size,material in parts:
        if name not in handles:
            h,reason=sub.add_new_subobject(u.AddNewSubobjectParams(parent_handle=handles[camera],new_class=u.StaticMeshComponent,blueprint_context=player))
            assert lib.is_handle_valid(h) and sub.rename_subobject(h,name),(name,reason)
            handles[name]=h
        obj=lib.get_object(lib.get_data(handles[name]));obj.modify()
        # The model and its place in the hand come from Scripts/BuildGaugeModel.py.
        if not obj.static_mesh:
            obj.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));obj.set_material(0,material)
            obj.set_editor_property('relative_location',u.Vector(*loc))
            obj.set_editor_property('relative_scale3d',u.Vector(*(v/100 for v in size)))
        obj.set_editor_property('visible',False)
        obj.set_editor_property('cast_shadow',False)
        obj.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    compile_bp(player)
    for name,show in [('DrawDepthGauge','true'),('StowDepthGauge','false')]:
        fn(player,name,''.join('(Rendering|SetVisibility :self '+g(p[0])+' :bNewVisibility '+show+')' for p in parts))
    compile_bp(player)
umg=u.get_default_object(u.UMGToolSet)
def existing(n):return u.find_object(None,hudpath+'.WBP_HUD:WidgetTree.'+n)
def edit(o,values):
    O.list_properties(o);O.get_properties(o,list(values));assert O.set_properties(o,json.dumps(values))
def add_widget(name,cls,parent):
    w=next((w for w in umg.call_method('GetWidgets',(hud,)).widgets if str(w.widget_name)==name),None)
    if not w:w=umg.call_method('AddWidget',(hud,cls,name,existing(parent),-1))
    umg.call_method('ToggleWidgetAsVariable',(hud,w.widget,True))
    return w
paper=add_widget('TreadPaper',u.Border,'RootCanvas')
edit(paper.slot,{'layoutData':{'offsets':{'left':0,'top':0,'right':388,'bottom':260},'anchors':{'minimum':{'x':.50,'y':.41},'maximum':{'x':.50,'y':.41}},'alignment':{'x':.5,'y':.5}},'zOrder':30})
edit(paper.widget,{'brushColor':{'r':.89,'g':.84,'b':.72,'a':1},'padding':{'left':20,'top':16,'right':20,'bottom':12},'visibility':'Collapsed'})
add_widget('TreadPaperRows',u.VerticalBox,'TreadPaper')
for name,parent in [('TreadPrompt','RootCanvas'),('TreadPaperTitle','TreadPaperRows'),('TreadPaperFront','TreadPaperRows'),('TreadPaperBrakes','TreadPaperRows')]:
    w=next((w for w in umg.call_method('GetWidgets',(hud,)).widgets if str(w.widget_name)==name),None)
    if not w:w=umg.call_method('AddWidget',(hud,u.TextBlock,name,existing(parent),-1))
    umg.call_method('ToggleWidgetAsVariable',(hud,w.widget,True))
    font=json.loads(O.get_properties(existing('ClipboardBody'),['font']))['font'];font['size']=16
    edit(w.widget,{'font':font,'autoWrapText':True,'visibility':'Collapsed','shadowOffset':{'x':1,'y':2},'shadowColorAndOpacity':{'r':0,'g':0,'b':0,'a':1}})
    if name=='TreadPrompt':
        edit(w.slot,{'layoutData':{'offsets':{'left':28,'top':112,'right':660,'bottom':148},'anchors':{'minimum':{'x':0,'y':0},'maximum':{'x':0,'y':0}},'alignment':{'x':0,'y':0}},'zOrder':27})
    else:
        edit(w.widget,{'visibility':'HitTestInvisible','shadowOffset':{'x':0,'y':0},'colorAndOpacity':{'specifiedColor':{'r':.035,'g':.027,'b':.022,'a':1},'colorUseRule':'UseColor_Specified'}})
        edit(w.slot,{'padding':{'left':0,'top':0,'right':0,'bottom':14}})
        if name=='TreadPaperTitle':edit(w.widget,{'text':'Vehicle safety inspection'})
def field(n):return '(Class|BPInspectableCar|Get'+n+' :self car)'
def widget(n):return '(Variables|WBP_HUD|Get'+n+')'
def vis(n,v):return '(Widget|SetVisibility :self '+widget(n)+' :InVisibility "'+v+'")'
def label(n,v):return '(Widget|SetText(Text) :self '+widget(n)+' :InText (Utilities|Text|ToText(String) '+v+'))'
def key(k):return '(Game|Player|WasInputKeyJustPressed :self pc :Key "'+k+'")'
def action(n):return '(Class|BPInspectableCar|'+n+' :self car)'
def pressed(k,n):return '(if '+key(k)+' '+action(n)+')'
bind='(bind car (Actor|GetActorOfClass :ActorClass "'+carpath+'.BP_InspectableCar_C")) (bind pc (Game|GetPlayerController 0))'
ready=AND('(== '+field('Phase')+' 1)','(not '+field('GameOver')+')','(not '+field('ShiftEnded')+')','(not '+field('CareerShopOpen')+')')
nearby='(< (Transformation|GetDistanceTo :self car :OtherActor (Game|GetPlayerPawn 0)) 390.0)'
enabled=AND(ready,nearby,'(not '+g('ClipboardOpen')+')','(not '+g('InterviewOpen')+')')
moved=AND('(== '+field('LaneX')+' 450.0)','(== '+field('BrakeStage')+' 2)')
atLift=AND('(== '+field('LaneX')+' 450.0)',rng('(.y (Transformation|GetActorLocation :self car))',440.0,480.0))
zone=field('TreadZone')
target=choose('(== '+zone+' 1)',q('N   Probe outer shoulder'),choose('(== '+zone+' 2)',q('N   Probe center groove'),choose('(== '+zone+' 3)',q('N   Probe inner shoulder'),q('Aim up at the underside of the front-right tire.'))))
raised='(> (.z (Transformation|GetActorLocation :self car)) 198.0)'
instructions=choose(raised,choose(field('TreadEquipped'),cat(target,q('    M   Stow gauge'),q('   |   '),field('TreadSlip')),q('M   Equip tread gauge    |    Sample all three grooves. Minimum 2 mm.')),choose(field('TreadFailed'),q('H   Safety hold - tread below 2 mm'),choose(field('TreadFiled'),q('Front-right tread inspection complete'),q('G   Raise lift for front-right tread inspection'))))
prompt=vis('TreadPrompt','HitTestInvisible')
body=bind+' (if '+AND(ready,'(> '+field('TreadRoute')+' 0)')+' '+prompt+label('TreadPrompt',q('Moving to the service lift. Stand clear of the driving lane.'))+' (elif '+AND(enabled,atLift)+' '+prompt+label('TreadPrompt',instructions)+pressed('M','EquipTreadGauge')+pressed('N','MeasureTread')+pressed('H','HoldForTread')+' (elif '+AND(enabled,'(== '+field('LaneX')+' 150.0)','(== '+field('BrakeStage')+' 2)')+' '+prompt+label('TreadPrompt',q('L   Send this SUV to the tread inspection lift'))+pressed('L','TransferToTreadLift')+' (else '+vis('TreadPrompt','Collapsed')+'))))'
body+=' (if '+AND(ready,g('ClipboardOpen'),'(or '+moved+' (> (+ '+field('TreadOuter')+' (+ '+field('TreadCenter')+' '+field('TreadInner')+')) 0))')+' '+vis('TreadPaper','HitTestInvisible')+label('TreadPaperFront',field('TreadSlip'))+label('TreadPaperBrakes',choose(moved,field('BrakeSlip'),q('')))+' (if '+AND(nearby,field('TreadFailed'),'(not '+g('InterviewOpen')+')')+' '+pressed('H','HoldForTread')+') (else '+vis('TreadPaper','Collapsed')+'))'
body+=' (bind inspector (Actor|GetActorOfClass :ActorClass "'+playerpath+'.BP_FirstPersonCharacter_C")) (bind draw '+AND(enabled,field('TreadEquipped'))+') (if (!= draw '+g('GaugeShown')+') '+setv('GaugeShown','draw')+' (if draw (Class|BPFirstPersonCharacter|DrawDepthGauge :self inspector) (else (Class|BPFirstPersonCharacter|StowDepthGauge :self inspector))))'
# The gauge's display holds the last groove measured, shown again on aiming back at it; it clears with the case.
seen='(select (== zone 1) '+field('TreadOuter')+' (select (== zone 2) '+field('TreadCenter')+' (select (== zone 3) '+field('TreadInner')+' 0)))'
body+=' (bind zone '+field('TreadZone')+') (bind seen '+seen+') (if (> seen 0) '+setv('GaugeReading','seen')+') (if (== (+ '+field('TreadOuter')+' (+ '+field('TreadCenter')+' '+field('TreadInner')+')) 0) '+setv('GaugeReading',0)+')'
LCD={'A':'02356789','B':'01234789','C':'013456789','D':'0235689','E':'0268','F':'045689','G':'2345689'}
# Each measurement blanks the reading for a moment, as a real gauge does, so a repeat value still shows it was taken.
now='(Utilities|Time|GetGameTimeInSeconds)'
body+=' (if '+AND(key('N'),'(> zone 0)')+' '+setv('GaugeFlashUntil','(+ '+now+' 0.25)')+') (bind lit '+AND('draw','(>= '+now+' '+g('GaugeFlashUntil')+')')+')'
body+=' (Rendering|SetVisibility :self (Class|BPFirstPersonCharacter|GetGaugeDigits :self inspector) :bNewVisibility lit)'
for k,digits in LCD.items():
    body+=' (Rendering|SetVisibility :self (Class|BPFirstPersonCharacter|GetGaugeSeg'+k+' :self inspector) :bNewVisibility '+AND('lit',OR(*(eq('GaugeReading',d) for d in digits)))+')'
for n,t in (('GaugeReading','int'),('GaugeFlashUntil','float')):
    if n not in B.list_variables(hud):B.add_variable(hud,n,t)
fn(hud,'UpdateTreadGauge',body);compile_bp(hud)
after(hud,'EventGraph','UpdateBrakeReadout','UpdateTreadGauge');compile_bp(hud)
for bp in ((hud,) if ui_only else (car,hud,player)):assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
print('TREAD_BUILD_SAVED')
