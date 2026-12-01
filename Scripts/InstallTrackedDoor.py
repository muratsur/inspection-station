"""Install measured hinge curves and the original textured leaves in the garage map."""
import unreal as U
from pathlib import Path
from editor_toolset.toolsets.blueprint import BlueprintTools as B
root=Path(U.Paths.convert_relative_path_to_full(U.Paths.project_dir()))
src=root/'Saved'/'TrackDoorBuild'
folder='/Game/InspectionStation/Doors/Tracked'
tools=U.AssetToolsHelpers.get_asset_tools()
def load(name):return U.load_asset(folder+'/'+name) if U.EditorAssetLibrary.does_asset_exist(folder+'/'+name) else None
def imported(file):
 name=file.stem
 if load(name):return load(name)
 t=U.AssetImportTask();t.filename=str(file);t.destination_path=folder;t.destination_name=name;t.automated=True;t.save=True
 if file.suffix=='.csv':
  fac=U.CSVImportFactory();opt=U.CSVImportSettings();opt.import_type=U.CSVImportType.ECSV_CURVE_VECTOR;fac.automated_import_settings=opt;t.factory=fac
 else:
  U.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
  fac=U.FbxFactory();opt=U.FbxImportUI();opt.import_mesh=True;opt.import_as_skeletal=False;opt.import_materials=False;opt.import_textures=False;opt.static_mesh_import_data.combine_meshes=True;t.options=opt;t.factory=fac
 tools.import_asset_tasks([t])
 asset=load(name)
 if not asset:raise RuntimeError(str(t.imported_object_paths))
 return asset
meshes=[imported(src/('SM_TrackLeaf%d.fbx'%i)) for i in range(4)]
frame=imported(src/'SM_TrackFrame.fbx')
curves=[imported(src/('CV_Track%d.csv'%i)) for i in range(4)]
for i,(mesh,cv) in enumerate(zip(meshes,curves)):
 print('TRACK_IMPORT',i,mesh.get_bounds(),cv.get_vector_value(5.66),cv.get_vector_value(330))
 assert abs(mesh.get_bounds().box_extent.x-110.8)<1 and abs(cv.get_vector_value(5.66).y-i*72.425)<.1
blueprints=[]
for i in range(4):
 name='BP_HingedSection%d'%i
 bp=load(name)
 if bp:
  blueprints.append(bp)
  continue
 bp=B.create(folder,name,U.StaticMeshActor.static_class())
 g=B.get_graph(bp,'EventGraph')
 def node(typ,x,y):
  n=B.create_node(g,typ,U.IntPoint(x,y));return n
 def pins(n,out):
  info=B._get_node_info(n);return {p.name:p.pin_id for p in (info.output_pins if out else info.input_pins)}
 def connect(a,b,n,m):
  p,q=pins(a,True),pins(n,False)
  if b not in p or m not in q:raise ValueError((b,list(p),m,list(q)))
  B.connect_pins(p[b],q[m])
 tick=B.add_event(bp,'ReceiveTick')
 parent=node('Actor|GetAttachParentActor',0,200)
 loc=node('Transformation|GetActorLocation',200,200)
 xyz=node('Math|Vector|BreakVector',400,200)
 curve=node('Math|Curves|GetVectorValue',600,240)
 out=node('Math|Vector|BreakVector',800,240)
 vec=node('Math|Vector|MakeVector',1000,180)
 rot=node('Math|Rotator|MakeRotator',1000,420)
 move=node('Transformation|SetActorRelativeLocation',1230,0)
 turn=node('Transformation|SetActorRelativeRotation',1480,0)
 for a,b,n,m in [(parent,'ReturnValue',loc,'self'),(loc,'ReturnValue',xyz,'InVec'),(xyz,'Z',curve,'InTime'),(curve,'ReturnValue',out,'InVec'),(out,'X',vec,'Y'),(out,'Y',vec,'Z'),(out,'Z',rot,'Roll'),(vec,'ReturnValue',move,'NewRelativeLocation'),(rot,'ReturnValue',turn,'NewRelativeRotation'),(tick,'then',move,'execute'),(move,'then',turn,'execute')]:connect(a,b,n,m)
 B.set_pin_value(pins(curve,False)['self'],curves[i].get_path_name())
 B.compile_blueprint(bp);U.EditorAssetLibrary.save_loaded_asset(bp);blueprints.append(bp)
U.EditorLoadingAndSavingUtils.load_map('/Game/InspectionStation/Maps/Lvl_Garage')
api=U.get_editor_subsystem(U.EditorActorSubsystem); actors=api.get_all_level_actors()
ref=next(a for a in actors if a.get_actor_label()=='SM_Metal_Door_001')
mat=ref.static_mesh_component.get_material(0)
def assign(a,mesh):
 c=a.static_mesh_component;c.set_mobility(U.ComponentMobility.MOVABLE);c.set_static_mesh(mesh);c.set_material(0,mat);return c
# Replace only instances owned by this installer on subsequent runs.
for actor in list(actors):
 label=actor.get_actor_label()
 if label in {'FixedTrack_EntryDoor','FixedTrack_ExitDoor'} or label in {
  f'{role}_HingedLeaf_{i}' for role in ('EntryDoor','ExitDoor') for i in range(4)}:
  api.destroy_actor(actor)
actors=api.get_all_level_actors()
for role in ['EntryDoor','ExitDoor']:
 ctrl=next(a for a in actors if U.Name(role) in a.tags);pos=ctrl.get_actor_location();rotation=ctrl.get_actor_rotation()
 assert abs(abs(rotation.yaw)-180)<.1 and abs(pos.z-5.66)<.1
 ctrl.static_mesh_component.set_visibility(False,False);ctrl.static_mesh_component.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
 fr=api.spawn_actor_from_class(U.StaticMeshActor,pos,rotation);fr.set_actor_label('FixedTrack_'+role)
 assign(fr,frame).set_collision_profile_name('NoCollision')
 fr.set_actor_enable_collision(False)
 for i,mesh in enumerate(meshes):
  leaf=api.spawn_actor_from_class(blueprints[i].generated_class(),pos,rotation);leaf.set_actor_label(role+'_HingedLeaf_'+str(i))
  comp=assign(leaf,mesh);comp.set_collision_profile_name('BlockAllDynamic')
  leaf.attach_to_actor(ctrl,U.Name(''),*[U.AttachmentRule.KEEP_WORLD]*3,False)
  leaf.set_actor_relative_location(U.Vector(0,0,i*72.425),False,False)
  assert leaf.get_attach_parent_actor()==ctrl
for a in actors:
 if a.get_actor_label().startswith(('SectionalDoorSlat_','GarageDoorFixedFrame_','GarageDoorOriginalPanel_')):api.destroy_actor(a)
exec((root/'Scripts'/'VerifyTrackedDoor.py').read_text(),{})
if not U.get_editor_subsystem(U.LevelEditorSubsystem).save_current_level():raise RuntimeError('Level save failed')
print('TRACKED_GARAGE_INSTALLED')


