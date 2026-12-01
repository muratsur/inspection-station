"""Add the smooth inner shoulder of the worn front-right tire."""
import sys
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tread_geometry import RADIUS,SHOULDER
car=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
folder='/Game/InspectionStation/Tread'
path=folder+'/SM_WornShoulder'
u.EditorAssetLibrary.make_directory(folder)
mesh=u.DynamicMesh()
# Closed annular section for a tyre of radius 36: bald across the inner groove and over the shoulder's chamfer
# (+Z is inboard), tapering onto the tread at both lips.
section=[u.Vector2D(x,z) for x,z in [(-1.5,-2.4),(.02,-2.5),(.20,-1.7),(.20,3.1),(.08,3.5),(-1.0,4.3),(-1.5,4.0)]]
u.GeometryScript_Primitives.append_revolve_polygon(mesh,u.GeometryScriptPrimitiveOptions(),u.Transform(),section,u.GeometryScriptRevolveOptions(),36,96)
if u.EditorAssetLibrary.does_asset_exist(path):
    mesh_asset=u.load_asset(path)
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,mesh_asset,u.GeometryScriptCopyMeshToAssetOptions(),u.GeometryScriptMeshWriteLOD())
else:
    mesh_asset,_=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,u.GeometryScriptCreateNewStaticMeshAssetOptions())
assert mesh_asset and u.EditorAssetLibrary.save_loaded_asset(mesh_asset,False)
asset=u.load_asset(path)
sub=u.get_engine_subsystem(u.SubobjectDataSubsystem);lib=u.SubobjectDataBlueprintFunctionLibrary
handles={str(lib.get_variable_name(lib.get_data(h))):h for h in sub.k2_gather_subobject_data_for_blueprint(car)}
if 'WornInnerShoulder' not in handles:
    h,msg=sub.add_new_subobject(u.AddNewSubobjectParams(parent_handle=handles['CarMesh'],new_class=u.StaticMeshComponent,blueprint_context=car))
    assert lib.is_handle_valid(h) and sub.rename_subobject(h,'WornInnerShoulder'),msg
else:h=handles['WornInnerShoulder']
obj=lib.get_object(lib.get_data(h));obj.modify();obj.set_static_mesh(asset)
obj.set_material(0,u.load_asset('/Game/InspectionStation/Underbody/M_Hose'))
obj.set_editor_property('visible',False);obj.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
B.compile_blueprint(car,True)
g=next((g for g in u.BlueprintEditorLibrary.list_graphs(car) if g.get_name()=='FitTreadWear'),None) or B.add_function_graph(car,'FitTreadWear')
B.write_graph_dsl(g,'''(fn FitTreadWear ()
 (bind band (Variables|Default|GetWornInnerShoulder))
 (bind show (and (Variables|Default|GetTreadWorn) (and (== (Variables|Default|GetPhase) 1) (== (Variables|Default|GetTreadRoute) 0))))
 (Rendering|SetVisibility :self band :bNewVisibility show)
 (if show
   (bind hub (Transformation|GetSocketLocation :self (Variables|Default|GetCarMesh) :InSocketName (Variables|Default|GetBnFRWheel)))
   (bind scale (select (== (Variables|Default|GetVariantIdx) 1) %.5f %.5f))
   (Transformation|SetWorldScale3D :self band :NewScale (Math|Vector|MakeVector scale scale 1.0))
   (Transformation|SetWorldRotation :self band :NewRotation (Math|Rotator|MakeRotator :Pitch 90.0))
   (Transformation|SetWorldLocation :self band :NewLocation (Math|Vector|MakeVector (+ (.x hub) %.2f) (.y hub) (.z hub)))))'''%(RADIUS[1]/36,RADIUS[2]/36,SHOULDER))
assert len(B.find_nodes(g,''))>12
B.compile_blueprint(car,True)
ev=B.get_graph(car,'EventGraph')
node=next(n for n in B.find_nodes(ev,'') if B._get_node_info(n).type_id.endswith('|AimTreadGauge'))
def pin(n,k,out=False):return next(p for p in (B._get_node_info(n).output_pins if out else B._get_node_info(n).input_pins) if p.name==k)
p=pin(node,'then',True);links=list(p.connected_pins)
if not any(B._get_node_info(l.node).type_id.endswith('|FitTreadWear') for l in links):
    n=B.create_node(ev,'CallFunction|FitTreadWear',u.IntPoint(300,-400))
    for l in links:B.break_pins(p.pin_id,l)
    B.connect_pins(p.pin_id,pin(n,'execute').pin_id)
    for l in links:B.connect_pins(pin(n,'then',True).pin_id,l)
B.compile_blueprint(car,True)
assert 'ERROR' not in str(car.get_editor_property('status')).upper()
assert u.EditorAssetLibrary.save_loaded_asset(car,False)
print('TREAD_WEAR_SAVED')
