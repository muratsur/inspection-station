"""Add the workshop receipt to lift-bay cases and file its marks as evidence reasons."""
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
car,hud=map(u.load_asset,(carpath,hudpath))
backup=root/'Saved/RepairReceipt/Original'
backup.mkdir(parents=True,exist_ok=True)
for path in [carpath,hudpath]:
    src=root/'Content'/(path.removeprefix('/Game/')+'.uasset')
    if not (backup/src.name).exists():shutil.copy2(src,backup/src.name)
q=json.dumps
def get(n):return '(Variables|Default|Get'+n+')'
def put(n,v):return '(Variables|Default|Set'+n+' '+v+')'
def field(n):return '(Class|BPInspectableCar|Get'+n+' :self car)'
def pick(condition,a,b):return '(Utilities|String|SelectString '+a+' '+b+' '+condition+')'
def append(a,b):return '(Utilities|String|Append '+a+' '+b+')'
def graph(bp,name):
    return next((g for g in u.BlueprintEditorLibrary.list_graphs(bp) if g.get_name()==name),None) or B.add_function_graph(bp,name)
def write(g,src):
    assert src.count('(')==src.count(')'),g.get_name()
    B.write_graph_dsl(g,src)
    assert len(B.find_nodes(g,''))>1
def fn(bp,name,body):write(graph(bp,name),'(fn '+name+' () '+body+')')
def show(n,v):return '(Rendering|SetVisibility :self '+get(n)+' :bNewVisibility '+v+' :bPropagateToChildren true)'
def vars(bp,fields):
    for n,t in fields:
        if n not in B.list_variables(bp):B.add_variable(bp,n,t)
    B.compile_blueprint(bp,True)
vars(car,[('ReceiptVIN','string'),('ReceiptMark','int'),('ReceiptVINCompared','bool')])
vars(hud,[('ReceiptOpen','bool')])
fn(car,'ResetExhaustCase',put('UnderbodyFitted','false')+put('UnderbodyCase','false')+put('BracketPhoto','0')+put('ReceiptVIN',q(''))+put('ReceiptMark','0')+put('ReceiptVINCompared','false')+show('ExhaustRepair','false'))
eligible='(and (== '+get('VariantIdx')+' 2) (and (== '+get('LaneX')+' 450.0) (< '+get('AnomalyType')+' 3)))'
# The existing VIN anomaly already generates a different document ID. For this
# customer the workshop receipt is the mismatched document; the manifest is genuine.
fit=put('ReceiptVIN',get('ManifestVIN'))+put('ManifestVIN',get('TrueVIN'))+show('ExhaustRepair','true')+show('StrappedParcel','(== '+get('AnomalyType')+' 1)')+show('BoxMesh','false')
fn(car,'FitExhaustCase','(if (not '+get('UnderbodyFitted')+') '+put('UnderbodyCase',eligible)+' (if '+get('UnderbodyCase')+' '+fit+') '+put('UnderbodyFitted','true')+')')
for name,value in [('MarkReceiptVIN',2),('MarkReceiptItem',1),('ClearReceiptMark',0)]:
    clear=put('EvidencePhoto','0')+put('EvidenceTexture','""')
    fn(car,name,'(if (!= '+get('EvidenceReason')+' '+str(value)+') '+clear+') '+put('ReceiptMark',str(value))+put('EvidenceReason',str(value))+put('EvidenceNotice',q('')))
g=graph(car,'CargoWellStatement')
src=B.read_graph_dsl(g)
if 'GetReceiptMark' not in src:
    vin='(== '+get('ReceiptMark')+' 2)'
    item='(== '+get('ReceiptMark')+' 1)'
    photograph='(and (> '+get('BracketPhoto')+' 0) (== '+get('BracketPhoto')+' '+get('EvidencePhoto')+'))'
    vindiff='(== '+get('AnomalyType')+' 2)'
    package='(== '+get('AnomalyType')+' 1)'
    def answer(c,a,b):return put('DriverReply',pick(c,q(a),q(b)))
    extra='(if '+get('UnderbodyCase')+' (if (== Topic 2) '+put('DriverReply',q('The shop welded a new exhaust hanger last week. Here is the paid receipt.'))+') (if (== Topic 3) (if '+vin+' (if '+get('ReceiptVINCompared')+' '+put('DriverChallenged','true')+answer(vindiff,'That receipt belongs to the other SUV. I gave you the wrong one.','Read the last digits again. That receipt is for this SUV.')+' (else '+put('DriverChallenged','false')+put('DriverReply',q('Compare the receipt with the VIN on this vehicle first.'))+')) (elif '+item+' (if '+photograph+' '+put('DriverChallenged','true')+answer(package,'The taped parcel is mine. The shop only fitted the hanger.','The photo shows the hanger supporting the pipe. That is the work on the receipt.')+' (else '+put('DriverChallenged','false')+put('DriverReply',q('Show me the photograph of the bracket you marked.'))+')) (elif '+vindiff+' '+put('DriverChallenged','false')+put('DriverReply',q('Which line on the receipt are you asking about?'))+')))))'
    write(g,src.rstrip()[:-1]+extra+')')
B.compile_blueprint(car,True)
umg=u.get_default_object(u.UMGToolSet)
def widget(name,cls,parent):
    w=next((w for w in umg.call_method('GetWidgets',(hud,)).widgets if str(w.widget_name)==name),None)
    if not w:w=umg.call_method('AddWidget',(hud,cls,name,parent,-1))
    umg.call_method('ToggleWidgetAsVariable',(hud,w.widget,True))
    return w
def edit(obj,values):
    O.list_properties(obj)
    O.get_properties(obj,list(values))
    assert O.set_properties(obj,json.dumps(values))
def existing(name):return u.find_object(None,hudpath+'.WBP_HUD:WidgetTree.'+name)
def color(rgb):return {'specifiedColor':dict(zip(('r','g','b','a'),[*rgb,1])),'colorUseRule':'UseColor_Specified'}
font=json.loads(O.get_properties(existing('ClipboardBody'),['font']))['font']
panel=widget('WorkshopReceipt',u.Border,existing('RootCanvas'))
edit(panel.slot,{'layoutData':{'offsets':{'left':40,'top':0,'right':560,'bottom':680},'anchors':{'minimum':{'x':0,'y':.15},'maximum':{'x':0,'y':.15}},'alignment':{'x':0,'y':0}},'zOrder':25})
edit(panel.widget,{'brushColor':{'r':.91,'g':.86,'b':.73,'a':1},'padding':{'left':28,'top':26,'right':28,'bottom':20},'visibility':'Collapsed'})
rows=widget('ReceiptRows',u.VerticalBox,panel.widget)
def line(name,label,size,parent,rgb,gap):
    w=widget(name,u.TextBlock,parent)
    f=dict(font);f['size']=size
    edit(w.widget,{'text':label,'font':f,'autoWrapText':True,'colorAndOpacity':color(rgb)})
    edit(w.slot,{'padding':{'left':0,'top':0,'right':0,'bottom':gap}})
    return w
ink=(.035,.029,.024)
line('ReceiptHeading','WEST BAY EXHAUST',28,rows.widget,ink,3)
line('ReceiptSubheading','Customer copy   /   Paid in full',16,rows.widget,ink,22)
line('ReceiptIdentification','',20,rows.widget,ink,18)
line('ReceiptItem','Rear exhaust hanger replacement\nRemove damaged hanger, weld replacement bracket and secure exhaust pipe.',18,rows.widget,ink,18)
line('ReceiptTotal','Parts     $24.00\nLabor     $56.00\nTotal paid     $80.00',17,rows.widget,ink,20)
line('ReceiptMarkLabel','',18,rows.widget,(.25,.055,.025),12)
line('ReceiptKeys','Z   Mark VIN discrepancy\nX   Mark unlisted item\nBackspace   Clear mark       J   Return',16,rows.widget,ink,0)
link=line('ReceiptLink','J   Read workshop receipt',16,existing('ClipboardRows'),(1,.76,.32),0)
edit(link.widget,{'visibility':'Collapsed'})
B.compile_blueprint(hud,True)
def h(n):return '(Variables|WBP_HUD|Get'+n+')'
def vis(n,v):return '(Widget|SetVisibility :self '+h(n)+' :InVisibility '+q(v)+')'
def label(n,v):return '(Widget|SetText(Text) :self '+h(n)+' :InText (Utilities|Text|ToText(String) '+v+'))'
def key(k):return '(Game|Player|WasInputKeyJustPressed :self pc :Key '+q(k)+')'
def call(n):return '(Class|BPInspectableCar|'+n+' :self car)'
bind='(bind car (Actor|GetActorOfClass :ActorClass '+q(carpath+'.BP_InspectableCar_C')+')) (bind pc (Game|GetPlayerController :PlayerIndex 0))'
can='(and '+get('ClipboardOpen')+' (and '+field('UnderbodyCase')+' (== '+field('Phase')+' 1)))'
recorded=pick(get('ClipboardVINChecked'),field('TrueVIN'),q('Use 1 to record the plate'))
body=vis('ReceiptLink','HitTestInvisible')+'(if '+get('ClipboardVINChecked')+' (Class|BPInspectableCar|SetReceiptVINCompared :self car :ReceiptVINCompared true))'
body+='(if '+key('J')+' '+put('ReceiptOpen','(not '+get('ReceiptOpen')+')')+')'
details=label('ReceiptIdentification',append(append(q('Receipt VIN   '),field('ReceiptVIN')),append(q('    |    Plate   '),recorded)))
for k,n in [('Z','MarkReceiptVIN'),('X','MarkReceiptItem'),('BackSpace','ClearReceiptMark')]:details+='(if '+key(k)+' '+call(n)+')'
marked=pick('(== '+field('ReceiptMark')+' 2)',q('Marked: vehicle VIN'),pick('(== '+field('ReceiptMark')+' 1)',q('Marked: unlisted item'),q('No discrepancy marked')))
details+=label('ReceiptMarkLabel',marked)
body+='(if '+get('ReceiptOpen')+' '+vis('WorkshopReceipt','HitTestInvisible')+details+' (else '+vis('WorkshopReceipt','Collapsed')+'))'
# Keep a receipt mark in sync when the player changes the filing reason with Q.
body+='(if (!= '+field('EvidenceReason')+' '+field('ReceiptMark')+') (Class|BPInspectableCar|SetReceiptMark :self car :ReceiptMark 0))'
fn(hud,'UpdateWorkshopReceipt',bind+' (if '+can+' '+body+' (else '+put('ReceiptOpen','false')+vis('WorkshopReceipt','Collapsed')+vis('ReceiptLink','Collapsed')+'))')
B.compile_blueprint(hud,True)
g=graph(hud,'EventGraph')
n=next(n for n in B.find_nodes(g,'') if B._get_node_info(n).type_id.endswith('|ShowServiceLiftHint'))
p=next(p for p in B._get_node_info(n).output_pins if p.name=='then')
links=list(p.connected_pins)
if not any(B._get_node_info(link.node).type_id.endswith('|UpdateWorkshopReceipt') for link in links):
    callnode=B.create_node(g,'CallFunction|UpdateWorkshopReceipt',u.IntPoint(770,640))
    info=B._get_node_info(callnode)
    for link in links:B.break_pins(p.pin_id,link)
    B.connect_pins(p.pin_id,next(x.pin_id for x in info.input_pins if x.name=='execute'))
    for link in links:B.connect_pins(next(x.pin_id for x in info.output_pins if x.name=='then'),link)
for bp in (car,hud):
    B.compile_blueprint(bp,True)
    assert 'ERROR' not in str(bp.get_editor_property('status')).upper()
for bp in (car,hud):assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
print('WORKSHOP_RECEIPT_SAVED')


