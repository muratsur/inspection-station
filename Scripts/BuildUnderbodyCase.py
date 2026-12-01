"""Install the SUV02 exhaust repair in the service lane and connect its evidence."""
import json
import shutil
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
car_path='/Game/InspectionStation/Blueprints/BP_InspectableCar'
hud_path='/Game/InspectionStation/UI/WBP_HUD'
car,hud=map(u.load_asset,[car_path,hud_path])
backup=root/'Saved/Underbody/Original'
backup.mkdir(parents=True,exist_ok=True)
for path in [car_path,hud_path]:
    src=root/'Content'/(path.removeprefix('/Game/')+'.uasset')
    if not (backup/src.name).exists():shutil.copy2(src,backup/src.name)

sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
lib=u.SubobjectDataBlueprintFunctionLibrary
handles={str(lib.get_variable_name(lib.get_data(h))):h for h in sub.k2_gather_subobject_data_for_blueprint(car)}
def component(name,parent,cls,loc):
    if name not in handles:
        h,reason=sub.add_new_subobject(u.AddNewSubobjectParams(parent_handle=handles[parent],new_class=cls,blueprint_context=car))
        assert lib.is_handle_valid(h) and sub.rename_subobject(h,name),(name,reason)
        handles[name]=h
    obj=lib.get_object(lib.get_data(handles[name]))
    obj.modify()
    obj.set_editor_property('relative_location',u.Vector(*loc))
    return obj

steel=u.load_asset('/Game/InspectionStation/Compartment/M_BrushedFastener')
rubber=u.load_asset('/Game/InspectionStation/Compartment/M_CargoLiner')

paper_path='/Game/InspectionStation/Underbody/M_ParcelPaper'
if u.EditorAssetLibrary.does_asset_exist(paper_path):
    paper=u.load_asset(paper_path)
else:
    paper=u.AssetToolsHelpers.get_asset_tools().create_asset('M_ParcelPaper','/Game/InspectionStation/Underbody',u.Material,u.MaterialFactoryNew())
    color=u.MaterialEditingLibrary.create_material_expression(paper,u.MaterialExpressionConstant3Vector)
    color.set_editor_property('constant',u.LinearColor(.43,.235,.085,1))
    u.MaterialEditingLibrary.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR)
    u.MaterialEditingLibrary.recompile_material(paper)
    assert u.EditorAssetLibrary.save_loaded_asset(paper,False)
group='ExhaustRepair'
# Behind the crossover's real right-hand muffler (BuildRealUnderbody.py), round its tailpipe: open to
# the pit below, above floor level and so out of sight while the car is down.
anchor=component(group,'CarMesh',u.SceneComponent,(-110,38,46))
anchor.set_editor_property('relative_rotation',u.Rotator())
def part(name,loc,size,mat,shape='Cube',pitch=0,parent=group):
    obj=component(name,parent,u.StaticMeshComponent,loc)
    obj.set_static_mesh(u.load_asset('/Engine/BasicShapes/'+shape))
    obj.set_editor_property('relative_scale3d',u.Vector(*(v/100 for v in size)))
    obj.set_editor_property('relative_rotation',u.Rotator(0,pitch,0))
    obj.set_material(0,mat)
    obj.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)

# The replacement hanger: two flat straps round the tailpipe, with room beside it for the parcel.
for i,x in enumerate([-6,6]):
    part('HangerFoot'+str(i),(x,.5,1.5),(3,26,.8),steel)
    part('HangerEar'+str(i),(x,-12.5,-9.5),(3,.8,22),steel)
    part('HangerSaddle'+str(i),(x,.5,-20.4),(3,26.8,.8),steel)
    part('HangerReturn'+str(i),(x,13.5,-9.5),(3,.8,22),steel)
    part('WeldBead'+str(i),(x,-12.5,1),(4,1.6,1.2),steel)
parcel=component('StrappedParcel',group,u.SceneComponent,(0,6.3,-12.2))
part('WrappedPacket',(0,0,0),(27,12,15),paper,parent='StrappedParcel')
for i,x in enumerate([-10,10]):
    part('ParcelTape'+str(i),(x,0,0),(3.4,12.4,15.4),rubber,parent='StrappedParcel')
anchor.set_visibility(False,True)
for name,typ in [('UnderbodyCase','bool'),('UnderbodyFitted','bool'),('BracketPhoto','int')]:
    if name not in B.list_variables(car):B.add_variable(car,name,typ)
B.compile_blueprint(car,True)
q=json.dumps
def get(n):return '(Variables|Default|Get'+n+')'
def put(n,v):return '(Variables|Default|Set'+n+' '+v+')'
def field(n):return '(Class|BPInspectableCar|Get'+n+' :self car)'
def show(n,v):return '(Rendering|SetVisibility :self '+get(n)+' :bNewVisibility '+v+' :bPropagateToChildren true)'
def fn(bp,name,body):
    graph=next((g for g in u.BlueprintEditorLibrary.list_graphs(bp) if g.get_name()==name),None) or B.add_function_graph(bp,name)
    dsl='(fn '+name+' () '+body+')'
    assert dsl.count('(')==dsl.count(')'),name
    B.write_graph_dsl(graph,dsl)
    assert len(B.find_nodes(graph,''))>1,name
def after(bp,g,n,name):
    info=B._get_node_info(n)
    port=next(p for p in info.output_pins if p.name=='then')
    links=list(port.connected_pins)
    if any(B._get_node_info(p.node).type_id.endswith('|'+name) for p in links):return
    call=B.create_node(g,'CallFunction|'+name,u.IntPoint(600,640))
    pins=B._get_node_info(call)
    for p in links:B.break_pins(port.pin_id,p)
    B.connect_pins(port.pin_id,next(p.pin_id for p in pins.input_pins if p.name=='execute'))
    for p in links:B.connect_pins(next(p.pin_id for p in pins.output_pins if p.name=='then'),p)
def hook(bp,graph,source,name):
    g=B.get_graph(bp,graph)
    after(bp,g,next(n for n in B.find_nodes(g,'') if B._get_node_info(n).type_id.endswith('|'+source)),name)

fn(car,'ResetExhaustCase',put('UnderbodyFitted','false')+put('UnderbodyCase','false')+put('BracketPhoto','0')+show(group,'false'))
eligible='(and (== '+get('VariantIdx')+' 2) (and (== '+get('LaneX')+' 450.0) (< '+get('AnomalyType')+' 2)))'
fn(car,'FitExhaustCase','(if (not '+get('UnderbodyFitted')+') '+put('UnderbodyCase',eligible)+' (if '+get('UnderbodyCase')+' '+show(group,'true')+show('StrappedParcel',get('HasContraband'))+show('BoxMesh','false')+') '+put('UnderbodyFitted','true')+')')
B.compile_blueprint(car,True)
hook(car,'ResetCar','ResetCargoWell','ResetExhaustCase')
hook(car,'EventGraph','FitCargoWell','FitExhaustCase')

# This function already receives the accepted interview's topic and runs last.
g=B.get_graph(car,'CargoWellStatement')
dsl=B.read_graph_dsl(g)
if 'GetUnderbodyCase' not in dsl:
    claim='The shop welded a new exhaust hanger last week. That is all they changed.'
    follow='(and '+get('AskedHistory')+' (and (> '+get('BracketPhoto')+' 0) (== '+get('BracketPhoto')+' '+get('EvidencePhoto')+')))'
    reply='(Utilities|String|SelectString "Yes, the taped parcel is mine. I left it off the manifest." "That is the replacement hanger. You can see the pipe seated in it." '+get('HasContraband')+')'
    extra='(if '+get('UnderbodyCase')+' (if (== Topic 2) '+put('DriverReply',q(claim))+') (if '+get('AskedHistory')+' '+put('DriverNotes','(Utilities|String|Append '+get('DriverNotes')+' '+q('  EXHAUST: '+claim)+')')+') (if (== Topic 3) '+put('DriverChallenged',follow)+' (if '+follow+' '+put('DriverReply',reply)+' (else '+put('DriverReply',q('Ask about the repair and show me a photograph of the hanger.'))+'))))'
    B.write_graph_dsl(g,dsl.rstrip()[:-1]+extra+')')
B.compile_blueprint(car,True)

carbind='(bind car (Actor|GetActorOfClass :ActorClass '+q(car_path+'.BP_InspectableCar_C')+'))'
cam='(Game|GetPlayerCameraManager :PlayerIndex 0)'
target='(Transformation|GetWorldLocation :self '+field(group)+')'
eye='(Camera|GetCameraLocation :self '+cam+')'
# Only a newly captured frame aimed at the raised rear hanger counts for follow-up.
look='(Math|Vector|GetForwardVector (Camera|GetCameraRotation :self '+cam+'))'
direction='(Math|Vector|GetUnitDirection(Vector) '+eye+' '+target+')'
near='(< (Math|Vector|Distance(Vector) '+eye+' '+target+') 200.0)'
facing='(> (Math|Vector|DotProduct '+look+' '+direction+') 0.94)'
raised='(> (.z (Transformation|GetActorLocation :self car)) 180.0)'
fn(hud,'RecordExhaustPhoto',carbind+' (if (and '+field('UnderbodyCase')+' (and '+raised+' (and '+near+' '+facing+'))) (Class|BPInspectableCar|SetBracketPhoto :self car :BracketPhoto '+get('PhotoSelected')+'))')
B.compile_blueprint(hud,True)
g=B.get_graph(hud,'EventGraph')
count=0
for n in list(B.find_nodes(g,'')):
    info=B._get_node_info(n)
    if info.type_id.endswith('|SetPhotoCount') and any(p.name=='PhotoCount' and p.connected_pins for p in info.input_pins):
        after(hud,g,n,'RecordExhaustPhoto')
        count+=1
assert count==3,count
for bp in [car,hud]:
    B.compile_blueprint(bp,True)
    assert 'ERROR' not in str(bp.get_editor_property('status')).upper()
for bp in [car,hud]:assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
print('UNDERBODY_BUILT')

