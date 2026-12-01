"""Build the SUV01 rear inspection well and hook it into the existing customer flow."""
import json
import shutil
from pathlib import Path

import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
from editor_toolset.toolsets.object import ObjectTools as O

root = Path(__file__).resolve().parents[1]
backup = root / 'Saved/Compartment/Backup'
backup.mkdir(parents=True, exist_ok=True)
car_path = '/Game/InspectionStation/Blueprints/BP_InspectableCar'
hud_path = '/Game/InspectionStation/UI/WBP_HUD'
car, hud = map(u.load_asset, [car_path, hud_path])
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
for path in (car_path, hud_path):
    src = root / 'Content' / (path.removeprefix('/Game/') + '.uasset')
    if not (backup / src.name).exists():
        shutil.copy2(src, backup / src.name)

folder = '/Game/InspectionStation/Compartment'
assets = u.AssetToolsHelpers.get_asset_tools()
def asset(name, cls, factory):
    path = folder + '/' + name
    if u.EditorAssetLibrary.does_asset_exist(path):
        return u.load_asset(path)
    return assets.create_asset(name, folder, cls, factory)

matlib = u.MaterialEditingLibrary
def finish(name, color, metal):
    m = asset(name, u.Material, u.MaterialFactoryNew())
    matlib.delete_all_material_expressions(m)
    rgb = matlib.create_material_expression(m, u.MaterialExpressionConstant3Vector)
    rgb.set_editor_property('constant', u.LinearColor(*color,1))
    matlib.connect_material_property(rgb, '', u.MaterialProperty.MP_BASE_COLOR)
    scalar = matlib.create_material_expression(m, u.MaterialExpressionConstant)
    scalar.set_editor_property('r', metal)
    matlib.connect_material_property(scalar, '', u.MaterialProperty.MP_METALLIC)
    matlib.recompile_material(m)
    assert u.EditorAssetLibrary.save_loaded_asset(m, False)
    return m

liner = finish('M_CargoLiner', (.045,.053,.058), .05)
steel = finish('M_BrushedFastener', (.48,.49,.46), .72)
target = asset('RT_InspectionMirror', u.TextureRenderTarget2D, u.TextureRenderTargetFactoryNew())
target.set_editor_property('size_x', 384)
target.set_editor_property('size_y', 256)
assert u.EditorAssetLibrary.save_loaded_asset(target, False)
glass = asset('M_InspectionMirror', u.Material, u.MaterialFactoryNew())
glass.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
matlib.delete_all_material_expressions(glass)
sample = matlib.create_material_expression(glass, u.MaterialExpressionTextureSample)
sample.set_editor_property('texture', target)
sample.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
# The cube's top-face UV axes differ from the capture's image axes.
uv=matlib.create_material_expression(glass,u.MaterialExpressionTextureCoordinate)
u_axis=matlib.create_material_expression(glass,u.MaterialExpressionComponentMask)
u_axis.set_editor_property('r',True)
u_axis.set_editor_property('g',False)
v_axis=matlib.create_material_expression(glass,u.MaterialExpressionComponentMask)
v_axis.set_editor_property('r',False)
v_axis.set_editor_property('g',True)
flip=matlib.create_material_expression(glass,u.MaterialExpressionOneMinus)
rotated=matlib.create_material_expression(glass,u.MaterialExpressionAppendVector)
matlib.connect_material_expressions(uv,'',u_axis,'')
matlib.connect_material_expressions(uv,'',v_axis,'')
matlib.connect_material_expressions(u_axis,'',flip,'')
matlib.connect_material_expressions(v_axis,'',rotated,'A')
matlib.connect_material_expressions(flip,'',rotated,'B')
matlib.connect_material_expressions(rotated,'',sample,'UVs')
matlib.connect_material_property(sample, 'RGB', u.MaterialProperty.MP_EMISSIVE_COLOR)
matlib.recompile_material(glass)
assert u.EditorAssetLibrary.save_loaded_asset(glass, False)

sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
lib = u.SubobjectDataBlueprintFunctionLibrary
handles = {str(lib.get_variable_name(lib.get_data(h))): h for h in sub.k2_gather_subobject_data_for_blueprint(car)}
def component(name, cls, parent, location, scale=(1,1,1), rotation=(0,0,0)):
    if name not in handles:
        params = u.AddNewSubobjectParams(parent_handle=handles[parent], new_class=cls, blueprint_context=car)
        handle, reason = sub.add_new_subobject(params)
        assert lib.is_handle_valid(handle) and sub.rename_subobject(handle, name), (name,reason)
        handles[name] = handle
    obj = lib.get_object(lib.get_data(handles[name]))
    obj.modify()
    for key,val in [('relative_location',u.Vector(*location)),('relative_rotation',u.Rotator(*rotation)),('relative_scale3d',u.Vector(*scale))]:
        obj.set_editor_property(key,val)
    return obj

cube = u.load_asset('/Engine/BasicShapes/Cube')
cyl = u.load_asset('/Engine/BasicShapes/Cylinder')
cardboard = u.load_asset('/Game/Tire_Repair_Shop/Meshes/Props/SM_Cardboard_Box')
def part(name,parent,loc,size,material,mesh=cube,rot=(0,0,0)):
    obj = component(name,u.StaticMeshComponent,parent,loc,size,rot)
    obj.set_static_mesh(mesh)
    if material: obj.set_material(0,material)
    obj.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return obj

# The hinge has unit scale so its children rotate together in centimeters.
component('CargoWell',u.SceneComponent,'CarMesh',(-150,0,80))
part('WellBase','CargoWell',(0,0,0),(.50,.73,.022),liner)
part('WellLeft','CargoWell',(0,-35,5),(.50,.025,.10),liner)
part('WellRight','CargoWell',(0,35,5),(.50,.025,.10),liner)
part('WellBack','CargoWell',(24,0,5),(.025,.73,.10),liner)
component('LinerHinge',u.SceneComponent,'CargoWell',(23,0,12))
part('LinerCover','LinerHinge',(-25,0,0),(.50,.73,.021),liner)
part('LinerLatch','LinerHinge',(-46,18,1.2),(.042,.042,.01),steel,cyl)
for i, yaw in enumerate([22,34,-12]):
    part('LatchScuff'+str(i),'LinerHinge',(-45+i,21+i*.45,1.08),(.052,.003,.0015),steel,rot=(0,0,yaw))
# A recessed lip and a catch are visible from the inserted inspection mirror.
part('WellLip','CargoWell',(-22,0,5),(.04,.74,.06),liner)
part('LatchTongue','CargoWell',(-18,18,8),(.08,.09,.018),steel)
part('RepairStrap','CargoWell',(0,0,3),(.28,.085,.018),steel)
for i,x in enumerate([-10,10]):
    part('RepairBolt'+str(i),'CargoWell',(x,0,4.2),(.034,.034,.02),steel,cyl)
parcel = part('WellParcel','CargoWell',(0,0,1),(1.0,.65,.35),None,cardboard)
part('ParcelLid','WellParcel',(0,0,22.2),(1,1,1),None,u.load_asset('/Game/Tire_Repair_Shop/Meshes/Props/SM_Cardboard_Box_Lid'))
component('InspectionTool',u.SceneComponent,'CargoWell',(-63,2,19))
part('MirrorStem','InspectionTool',(-6,0,-1),(.30,.018,.018),steel)
part('MirrorBezel','InspectionTool',(5,0,0),(.16,.22,.020),steel,rot=(0,28,0))
part('MirrorGlass','InspectionTool',(4.6,0,1.1),(.15,.21,.005),glass,rot=(0,28,0))
capture=component('MirrorLens',u.SceneCaptureComponent2D,'CargoWell',(-33,18,9),rotation=(0,1,0))
lamp=component('MirrorLight',u.PointLightComponent,'InspectionTool',(24,16,-10))
lamp.set_editor_property('intensity',3.0)
lamp.set_editor_property('attenuation_radius',90.0)
lamp.set_editor_property('cast_shadows',False)
capture.set_editor_property('texture_target',target)
capture.set_editor_property('override_custom_near_clipping_plane',True)
capture.set_editor_property('custom_near_clipping_plane',1.0)
capture.set_editor_property('capture_every_frame',False)
capture.set_editor_property('capture_on_movement',False)
capture.set_editor_property('fov_angle',65)
capture.set_editor_property('capture_source',u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
lib.get_object(lib.get_data(handles['CargoWell'])).set_visibility(False,True)
for name in ('MirrorOut','LinerRaised','WellInitialized'):
    if name not in B.list_variables(car): B.add_variable(car,name,'bool')
B.compile_blueprint(car,True)

q=json.dumps
def get(name): return '(Variables|Default|Get'+name+')'
def put(name,v): return '(Variables|Default|Set'+name+' '+v+')'
def field(name): return '(Class|BPInspectableCar|Get'+name+' :self car)'
def visible(name,value):
    return f'(Rendering|SetVisibility :self {get(name)} :bNewVisibility {value} :bPropagateToChildren true)'
def fn(bp,name,body):
    g=B.get_graph(bp,name) or B.add_function_graph(bp,name)
    B.write_graph_dsl(g,'(fn '+name+' () '+body+')')
    assert len(B.find_nodes(g,''))>1,name
def hook(bp,graph,source,name):
    g=B.get_graph(bp,graph)
    n=next(n for n in B.find_nodes(g,'') if B._get_node_info(n).type_id.endswith(source))
    out=next(p for p in B._get_node_info(n).output_pins if p.name=='then')
    links=list(out.connected_pins)
    if any(B._get_node_info(p.node).type_id.endswith('|'+name) for p in links):return
    call=B.create_node(g,'CallFunction|'+name,u.IntPoint(400,650))
    info=B._get_node_info(call)
    for p in links:B.break_pins(out.pin_id,p)
    B.connect_pins(out.pin_id,next(p.pin_id for p in info.input_pins if p.name=='execute'))
    for p in links:B.connect_pins(next(o.pin_id for o in info.output_pins if o.name=='then'),p)

variant='(== '+get('VariantIdx')+' 1)'
cargo='(and '+get('HasContraband')+' (== '+get('AnomalyType')+' 1))'
def angle(pitch):
    return f'(Transformation|SetRelativeRotation :self {get("LinerHinge")} :NewRotation (Math|Rotator|MakeRotator :Pitch {pitch}))'
fn(car,'StowInspectionMirror',put('MirrorOut','false')+visible('InspectionTool','false')+'(Class|SceneCaptureComponent|SetCaptureEveryFrame :self '+get('MirrorLens')+' :bCaptureEveryFrame false)')
fn(car,'DeployInspectionMirror',put('MirrorOut','true')+visible('InspectionTool','true')+
   '(Class|SceneCaptureComponent|SetCaptureEveryFrame :self '+get('MirrorLens')+' :bCaptureEveryFrame true)')
fn(car,'LiftCargoLiner',angle('-68')+put('LinerRaised','true')+'(CallFunction|StowInspectionMirror)')
reset='(CallFunction|StowInspectionMirror)'+put('WellInitialized','false')+put('LinerRaised','false')+put('MirrorOut','false')+angle('0')+visible('CargoWell','false')
fn(car,'ResetCargoWell',reset)
init=visible('CargoWell','true')+visible('InspectionTool','false')+visible('WellParcel',cargo)
for name in ('RepairStrap','RepairBolt0','RepairBolt1'): init+=visible(name,'(not '+cargo+')')
init+='(if '+cargo+' '+visible('BoxMesh','false')+')'
fn(car,'FitCargoWell','(if (not '+get('WellInitialized')+') (if '+variant+' '+init+') '+put('WellInitialized','true')+')')
B.compile_blueprint(car,True)
hook(car,'ResetCar','|ResetDriverInterview','ResetCargoWell')
hook(car,'EventGraph','|UpdateDriverPerformance','FitCargoWell')
B.compile_blueprint(car,True)

# A contextual prompt is independent of the evidence notices and menu text.
umg=u.get_default_object(u.UMGToolSet)
canvas=u.find_object(None,hud_path+'.WBP_HUD:WidgetTree.RootCanvas')
items=umg.call_method('GetWidgets',(hud,)).widgets
item=next((w for w in items if str(w.widget_name)=='WellPrompt'),None)
if not item:item=umg.call_method('AddWidget',(hud,u.TextBlock,'WellPrompt',canvas,-1))
umg.call_method('ToggleWidgetAsVariable',(hud,item.widget,True))
def edit(obj,values):
    O.list_properties(obj)
    O.get_properties(obj,list(values))
    assert O.set_properties(obj,json.dumps(values))
edit(item.slot,{'layoutData':{'offsets':{'left':0,'top':-126,'right':900,'bottom':50},'anchors':{'minimum':{'x':.5,'y':1},'maximum':{'x':.5,'y':1}},'alignment':{'x':.5,'y':1}}})
edit(item.widget,{'text':'','justification':'Center','visibility':'Collapsed'})
B.compile_blueprint(hud,True)
prompt='(Variables|WBP_HUD|GetWellPrompt)'
key=lambda k:'(Game|Player|WasInputKeyJustPressed :self pc :Key '+q(k)+')'
show=lambda state:'(Widget|SetVisibility :self '+prompt+' :InVisibility '+q(state)+')'
call=lambda n:'(Class|BPInspectableCar|'+n+' :self car)'
select=lambda cond,a,b:'(Utilities|String|SelectString '+q(a)+' '+b+' '+cond+')'
blocked='(or '+get('ClipboardOpen')+' (or '+get('InterviewOpen')+' '+field('CareerShopOpen')+'))'
near='(< (Math|Vector|Distance(Vector) (Transformation|GetWorldLocation :self '+field('CargoWell')+') (Transformation|GetActorLocation :self (Game|GetPlayerPawn :PlayerIndex 0))) 175.0)'
ready='(and (== '+field('VariantIdx')+' 1) (and (== '+field('Phase')+' 1) (and '+field('OpenRD')+' (and '+near+' (not '+blocked+')))))'
hint=select(field('MirrorOut'),'Mirror: the latch sits above a second lip.   X  Lift liner    M  Stow mirror',q('Fresh scratches around the liner fastener.    M  Insert mirror'))
found='(and '+field('HasContraband')+' (== '+field('AnomalyType')+' 1))'
finding=select(found,'Unlisted parcel beneath liner.    C  Photograph',q('Bolted repair strap beneath liner.    C  Photograph'))
hint='(Utilities|String|SelectString '+finding+' '+hint+' '+field('LinerRaised')+')'
actions='(if (not '+field('LinerRaised')+') (if '+key('M')+' (if '+field('MirrorOut')+' '+call('StowInspectionMirror')+' (else '+call('DeployInspectionMirror')+'))) (if (and '+field('MirrorOut')+' '+key('X')+') '+call('LiftCargoLiner')+'))'
fn(hud,'UpdateCargoInspection','(bind car (Actor|GetActorOfClass :ActorClass '+q(car_path+'.BP_InspectableCar_C')+')) (bind pc (Game|GetPlayerController :PlayerIndex 0)) (if '+ready+' '+actions+show('HitTestInvisible')+'(Widget|SetText(Text) :self '+prompt+' :InText (Utilities|Text|ToText(String) '+hint+')) (else '+show('Collapsed')+' (if '+field('MirrorOut')+' '+call('StowInspectionMirror')+')))')
B.compile_blueprint(hud,True)
hook(hud,'EventGraph','|UpdateDriverInterview','UpdateCargoInspection')
B.compile_blueprint(hud,True)
# Keep the interview's initial claim identical across both cargo-well cases.
# Hook the end of the accepted interview branch to preserve its range and phase checks.
g=B.get_graph(car,'CargoWellStatement') or B.add_function_graph(car,'CargoWellStatement')
entry=next(n for n in B.find_nodes(g,'') if isinstance(n,u.K2Node_FunctionEntry))
for name,typ in [('Topic','int'),('Examined','bool')]:
    if name not in [p.name for p in B._get_node_info(entry).output_pins]:
        B.add_function_param(g,name,typ,True)
message='(Utilities|String|SelectString '+q('That parcel under the liner is mine. I left it off the declaration.')+' '+q('The shop bolted that strap over a crack in the spare-wheel well. The liner had to come out.')+' '+cargo+')'
applies='(and '+variant+' (or (not '+get('HasContraband')+') '+cargo+'))'
declaration='The rear cargo area is empty. I have no parcel to declare.'
body='(if '+applies+' (if (== Topic 1) '+put('DriverReply',q(declaration))+') (if '+get('AskedCargo')+' '+put('DriverNotes','(Utilities|String|Append '+get('DriverNotes')+' '+q('  REAR HATCH: '+declaration)+')')+') (if (and (== Topic 3) '+get('AskedCargo')+') (if (and Examined '+get('LinerRaised')+') '+put('DriverChallenged','true')+put('DriverReply',message)+' (else '+put('DriverChallenged','false')+put('DriverReply',q('I already declared the load. What did you find under the cargo liner?'))+'))))'
B.write_graph_dsl(g,'(fn CargoWellStatement (Topic Examined) '+body+')')
B.compile_blueprint(car,True)
g=B.get_graph(car,'AskDriver')
interview=B.read_graph_dsl(g)
if 'CallFunction|CargoWellStatement' not in interview:
    # Place the follow-up inside the existing availability branch.
    end=interview.rfind(')')
    branch_end=interview.rfind(')',0,end)
    interview=interview[:branch_end]+' (CallFunction|CargoWellStatement :Topic Topic :Examined Examined)'+interview[branch_end:]
    B.write_graph_dsl(g,interview)
B.compile_blueprint(car,True)

for bp in (car,hud):
    assert 'ERROR' not in str(bp.get_editor_property('status')).upper(), str(bp)
for bp in (car,hud): assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
u.log('HIDDEN_COMPARTMENT_BUILT')







