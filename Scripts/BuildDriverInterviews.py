"""Run inside the owning Unreal editor. Builds the driver interview feature."""
import json, shutil, re
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
from editor_toolset.toolsets.object import ObjectTools as O

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'Saved/Interviews'; OUT.mkdir(exist_ok=True)
CAR='/Game/InspectionStation/Blueprints/BP_InspectableCar'
HUD='/Game/InspectionStation/UI/WBP_HUD'
car=u.load_asset(CAR); hud=u.load_asset(HUD)
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), 'Stop PIE before building'
backup=OUT/'Backup';backup.mkdir(exist_ok=True)
for relative in ['Blueprints/BP_InspectableCar','UI/WBP_HUD']:
    dst=backup/(Path(relative).name+'.uasset')
    if not dst.exists():shutil.copy2(ROOT/'Content/InspectionStation'/(relative+'.uasset'),dst)

def quote(s):return json.dumps(s).replace('\\n','\n')
def get(n):return '(Variables|Default|Get'+n+')'
def put(n,v):return '(Variables|Default|Set'+n+' '+v+')'
def choose(cond,a,b):return '(Utilities|String|SelectString '+a+' '+b+' '+cond+')'
def append(*s):
    if len(s)==1:return s[0]
    return '(Utilities|String|Append '+s[0]+' '+append(*s[1:])+')'
def variants(items):
    value=quote(items[-1])
    for i in reversed(range(len(items)-1)):value=choose('(== '+get('DriverPersona')+' '+str(i)+')',quote(items[i]),value)
    return value
def fields(bp,items):
    existing=list(B.list_variables(bp))
    for n,t in items.items():
        if n not in existing:B.add_variable(bp,n,t)
def graph(bp,name):
    try:return B.get_graph(bp,name) or B.add_function_graph(bp,name)
    except Exception:return B.add_function_graph(bp,name)
def fn(bp,name,body,params=(),outputs=()):
    g=graph(bp,name)
    # Function parameters are only created on the first build.
    entry=next(n for n in B.find_nodes(g,'') if isinstance(n,u.K2Node_FunctionEntry))
    existing={p.name for p in B._get_node_info(entry).output_pins}
    for n,t in params:
        if n not in existing:B.add_function_param(g,n,t,True)
    if outputs:
        results=[n for n in B.find_nodes(g,'') if isinstance(n,u.K2Node_FunctionResult)]
        present={p.name for r in results for p in B._get_node_info(r).input_pins}
        for n,t in outputs:
            if n not in present:B.add_function_param(g,n,t,False)
    code='(fn '+name+' ('+' '.join(n for n,t in params)+') '+body+')'
    parens=re.sub(r'"(?:\\.|[^"\\])*"','',code)
    assert parens.count('(')==parens.count(')'), name+' has unbalanced DSL'
    (OUT/(name+'.dsl')).write_text(code)
    B.write_graph_dsl(g,code)
    assert len(B.find_nodes(g,''))>1, name+' produced an empty graph'
    return g
def pin(node,name,out=False):
    return next(p.pin_id for p in (B._get_node_info(node).output_pins if out else B._get_node_info(node).input_pins) if p.name==name)
def splice_after(g,source,function):
    out=pin(source,'then',True)
    links=list(next(p for p in B._get_node_info(source).output_pins if p.name=='then').connected_pins)
    if any(function in B._get_node_info(p.node).type_id for p in links):return None
    node=B.create_node(g,'CallFunction|'+function,u.IntPoint(12000,3000))
    for link in links:B.break_pins(out,link)
    B.connect_pins(out,pin(node,'execute'))
    for link in links:B.connect_pins(pin(node,'then',True),link)
    return node

fields(car,{'DriverPersona':'int','DriverName':'string','DriverPurpose':'string',
    'DriverReply':'string','DriverNotes':'string','DriverReaction':'string',
    'AskedPurpose':'bool','AskedCargo':'bool','AskedHistory':'bool','DriverChallenged':'bool'})
fields(hud,{'InterviewOpen':'bool'})
B.compile_blueprint(car);B.compile_blueprint(hud)

reset=put('DriverPersona','(Math|Random|RandomIntegerInRange 0 3)')
reset+=put('DriverName',variants(['NORA HALE  /  LOCAL COURIER','MALIK REED  /  NIGHT-SHIFT WORKER','EVA MARSH  /  INDEPENDENT MECHANIC','OWEN PIKE  /  MARKET TRADER']))
reset+=put('DriverPurpose',variants([
    'I am returning to the depot after my last delivery. They need the car for tomorrow.',
    'I am on my way to the night shift. I left early in case the inspection took a while.',
    'I am taking this car back to the workshop. The owner asked me to bring it through inspection.',
    'The market has closed. I am heading home before the next morning run.']))
reset+=put('DriverReply',quote('The driver waits at the window. Ask a question to begin.'))
reset+=put('DriverNotes',quote('No statement recorded yet.'))+put('DriverReaction',quote(''))
for n in ['AskedPurpose','AskedCargo','AskedHistory','DriverChallenged']:reset+=put(n,'false')
fn(car,'ResetDriverInterview',reset)
available='(and (== '+get('Phase')+' 1) (and (not '+get('GameOver')+') (and (not '+get('CareerShopOpen')+') (< (Transformation|GetDistanceTo :OtherActor (Game|GetPlayerPawn :PlayerIndex 0)) 450.0))))'
fn(car,'CanInterview','(return '+available+')',outputs=[('Available','bool')])

bad=get('HasContraband');atype=get('AnomalyType')
is_type=lambda n:'(and '+bad+' (== '+atype+' '+str(n)+'))'
# Initial claims depend on background, never on hidden guilt. The same claim can be
# truthful or contradicted by the car; memorizing a line must not identify a case.
cargo=variants([
    'The deliveries are finished. Only my own things remain; nobody gave me anything else.',
    'Just my things for work. I am not carrying anything for somebody else.',
    'Nothing to declare. Nobody left a package with me before this trip.',
    'No cargo to declare. Everything left in the car belongs to me.'])
history=variants([
    'The VIN and paint match the papers. There have been no wheel changes.',
    'Original identity plate, same paint, same wheel set. The manifest is correct.',
    'The plate is original, the paint is unchanged and the wheels are one matching set.',
    'No repaint or replacement wheels. The identity number agrees with the paperwork.'])
branches='(if (== Topic 0) '+put('AskedPurpose','true')+put('DriverReply',get('DriverPurpose'))+')'
branches+=' (if (== Topic 1) '+put('AskedCargo','true')+put('DriverReply',cargo)+')'
branches+=' (if (== Topic 2) '+put('AskedHistory','true')+put('DriverReply',history)+')'
ready='(or (and '+get('AskedHistory')+' (or KnownVIN KnownPaint)) (and Examined (or '+get('AskedCargo')+' '+get('AskedHistory')+')))'
challenge=choose('(and '+is_type(2)+' (and KnownVIN '+get('AskedHistory')+'))',quote('I said the plate was original. All right, I did not compare it myself. The seller gave me those papers.'),
    choose('(and '+is_type(4)+' (and KnownPaint '+get('AskedHistory')+'))',quote('I said it was never repainted. The body shop did work on it last month. I have not updated the papers.'),
    choose('(and '+is_type(3)+' (and Examined '+get('AskedHistory')+'))',quote('I said the wheels were one set. One was replaced with a used wheel. I do not have a receipt for it.'),
    choose('(and '+is_type(1)+' (and Examined '+get('AskedCargo')+'))',quote('I said nobody gave me anything. Someone did hand me a package before I left. I should have mentioned it.'),
    quote('That is the account I can give you. Check the car against the documents and make your decision.')))))
branches+=' (if (== Topic 3) (if '+ready+' '+put('DriverChallenged','true')+put('DriverReply',challenge)+' (else '+put('DriverReply',quote('Ask about the load or vehicle first. Then record VIN/paint, or examine a panel and attach a photo, before following up.'))+')))'
notes=append(choose(get('AskedPurpose'),quote('PURPOSE: '),quote('')),choose(get('AskedPurpose'),get('DriverPurpose'),quote('')),
    choose(get('AskedCargo'),append(quote('\nDECLARATION: '),cargo),quote('')),
    choose(get('AskedHistory'),append(quote('\nVEHICLE: '),history),quote('')))
fn(car,'AskDriver','(if '+available+' '+branches+put('DriverNotes',notes)+')',params=[('Topic','int'),('KnownVIN','bool'),('KnownPaint','bool'),('Examined','bool')])
reaction=choose('Accused',choose(get('LastGood'),quote('I will wait for the written report. Tell me where I need to go.'),quote('I disagree with this seizure. Please put your reasons in the report.')),
    variants(['Thank you. I will get this car back to the depot.','Thanks. I can still make the start of my shift.','Understood. I will take it back to the workshop.','Thank you. I will be on my way.']))
fn(car,'DriverVerdictReaction',put('EvidenceNotice',quote(''))+put('DriverReaction',reaction)+put('LastMessage','(Utilities|Text|ToText(String) '+append('(Utilities|String|ToString(Text) '+get('LastMessage')+')',quote('\nDRIVER: '),get('DriverReaction'))+')'),params=[('Accused','bool')])
B.compile_blueprint(car,True)
g=B.get_graph(car,'ResetCar');entry=next(n for n in B.find_nodes(g,'') if isinstance(n,u.K2Node_FunctionEntry))
splice_after(g,entry,'ResetDriverInterview')
g=B.get_graph(car,'Report');entry=next(n for n in B.find_nodes(g,'') if isinstance(n,u.K2Node_FunctionEntry))
for n in B.find_nodes(g,''):
    if B._get_node_info(n).type_id.endswith('|SetLastMessage'):
        if not next(p for p in B._get_node_info(n).output_pins if p.name=='then').connected_pins:continue
        added=splice_after(g,n,'DriverVerdictReaction')
        if added:B.connect_pins(pin(entry,'Accused',True),pin(added,'Accused'))
B.compile_blueprint(car,True)
assert u.EditorAssetLibrary.save_loaded_asset(car)
u.log('INTERVIEW_CAR_READY')

umg=u.get_default_object(u.UMGToolSet)
def edit(obj,values):
    O.list_properties(obj);O.get_properties(obj,list(values));assert O.set_properties(obj,json.dumps(values))
def widget(name,cls,parent):
    tree=umg.call_method('GetWidgets',(hud,))
    existing=next((w for w in tree.widgets if str(w.widget_name)==name),None)
    item=existing or umg.call_method('AddWidget',(hud,cls,name,parent,-1))
    umg.call_method('ToggleWidgetAsVariable',(hud,item.widget,True))
    return item
root=u.find_object(None,HUD+'.WBP_HUD:WidgetTree.RootCanvas')
panel=widget('DriverInterviewPanel',u.Border,root)
edit(panel.slot,{'layoutData':{'offsets':{'left':0,'top':0,'right':960,'bottom':780},'anchors':{'minimum':{'x':.5,'y':.5},'maximum':{'x':.5,'y':.5}},'alignment':{'x':.5,'y':.5}},'zOrder':30})
edit(panel.widget,{'brushColor':{'r':.012,'g':.021,'b':.029,'a':.98},'padding':{'left':32,'top':26,'right':32,'bottom':26},'visibility':'Collapsed'})
rows=widget('DriverInterviewRows',u.VerticalBox,panel.widget)
font=json.loads(O.get_properties(u.find_object(None,HUD+'.WBP_HUD:WidgetTree.ClipboardBody'),['font']))['font']
for name,label,size,color in [
    ('DriverInterviewTitle','DRIVER INTERVIEW',30,(1,.76,.32)),
    ('DriverInterviewIdentity','DRIVER',23,(.92,.94,.98)),
    ('DriverInterviewPrompt','6  PURPOSE     7  DECLARATION     8  VEHICLE\n9  FOLLOW UP ON EVIDENCE     T  CLOSE',19,(1,.76,.32)),
    ('DriverInterviewReply','Ask a question to begin.',23,(.95,.95,.95)),
    ('DriverInterviewRecord','No statement recorded yet.',18,(.64,.73,.82)),
    ('DriverInterviewFootnote','Statements are leads. Compare them with the car and today\'s directive.\nTab opens your evidence clipboard.',17,(.74,.78,.82))]:
    item=widget(name,u.TextBlock,rows.widget)
    f=dict(font);f['size']=size
    edit(item.widget,{'text':label,'font':f,'autoWrapText':True,'colorAndOpacity':{'specifiedColor':dict(zip(['r','g','b','a'],[*color,1])),'colorUseRule':'UseColor_Specified'}})
    edit(item.slot,{'padding':{'left':0,'top':0,'right':0,'bottom':18}})
B.compile_blueprint(hud,True)

cg=lambda n:'(Class|BPInspectableCar|Get'+n+' :self car)'
hg=lambda n:'(Variables|WBP_HUD|Get'+n+')'
key=lambda k:'(Game|Player|WasInputKeyJustPressed :self pc :Key '+quote(k)+')'
settext=lambda n,s:'(Widget|SetText(Text) :self '+hg(n)+' :InText (Utilities|Text|ToText(String) '+s+'))'
examined='(and (or '+get('ClipboardSeenFL')+' (or '+get('ClipboardSeenFR')+' (or '+get('ClipboardSeenRL')+' (or '+get('ClipboardSeenRR')+' '+get('ClipboardSeenRD')+')))) (> '+cg('EvidencePhoto')+' 0))'
body='(bind car (Actor|GetActorOfClass :ActorClass '+quote(CAR+'.BP_InspectableCar_C')+')) (bind pc (Game|GetPlayerController :PlayerIndex 0))'
body+='(if (Class|BPInspectableCar|CanInterview :self car) (if '+key('T')+' '+put('InterviewOpen','(not '+get('InterviewOpen')+')')+') (else '+put('InterviewOpen','false')+'))'
body+='(if '+key('Tab')+' '+put('InterviewOpen','false')+')'
body+='(if '+get('InterviewOpen')+' '+put('ClipboardOpen','false')
for k,topic in [('Six',0),('Seven',1),('Eight',2),('Nine',3)]:
    body+='(if '+key(k)+' (Class|BPInspectableCar|AskDriver :self car :Topic '+str(topic)+' :KnownVIN '+get('ClipboardVINChecked')+' :KnownPaint '+get('ClipboardPaintChecked')+' :Examined '+examined+'))'
body+=settext('DriverInterviewIdentity',cg('DriverName'))+settext('DriverInterviewReply',cg('DriverReply'))+settext('DriverInterviewRecord',cg('DriverNotes'))
body+='(Widget|SetVisibility :self '+hg('DriverInterviewPanel')+' :InVisibility "Visible") (else (Widget|SetVisibility :self '+hg('DriverInterviewPanel')+' :InVisibility "Collapsed")))'
fn(hud,'UpdateDriverInterview',body)
B.compile_blueprint(hud,True)
g=B.get_graph(hud,'EventGraph')
source=next(n for n in B.find_nodes(g,'') if B._get_node_info(n).type_id.endswith('|UseCareerEquipment'))
splice_after(g,source,'UpdateDriverInterview')
hint=u.find_object(None,HUD+'.WBP_HUD:WidgetTree.ControlsHint')
edit(hint,{'text':'E INSPECT    T INTERVIEW    C PHOTO    TAB CLIPBOARD    R SEIZE    F PASS    ESC PAUSE'})
B.compile_blueprint(hud,True)
assert u.EditorAssetLibrary.save_loaded_asset(hud)
u.log('DRIVER_INTERVIEWS_BUILT')

