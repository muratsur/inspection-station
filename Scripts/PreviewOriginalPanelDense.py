"""Import the dense test mesh and preview it without saving the level."""
import unreal

task = unreal.AssetImportTask()
task.filename = 'D:/Projects/InspectionStation/Saved/OriginalPanelDenseTrial.fbx'
task.destination_path = '/Game/InspectionStation/Doors/Trial'
task.destination_name = 'SM_OriginalPanelDenseTrial'
task.automated = True
task.replace_existing = True
task.save = True
options = unreal.FbxImportUI()
options.import_mesh = True
options.import_as_skeletal = False
options.import_materials = False
options.import_textures = False
options.static_mesh_import_data.auto_generate_collision = False
task.options = options
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
meshes = [unreal.load_asset(path) for path in task.imported_object_paths]
meshes = [mesh for mesh in meshes if isinstance(mesh, unreal.StaticMesh)]
if len(meshes) != 1:
    raise RuntimeError('Expected one imported trial static mesh: ' + str(task.imported_object_paths))
api = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = api.get_all_level_actors()
mat = unreal.load_asset('/Game/InspectionStation/Doors/M_GarageDoorSectionalPanelV5')
for a in actors:
    if a.get_actor_label().startswith('SectionalDoorSlat_'):
        a.static_mesh_component.set_visibility(False, False)
    elif any(str(tag) in ('EntryDoor', 'ExitDoor') for tag in a.tags):
        a.static_mesh_component.set_static_mesh(meshes[0])
        a.static_mesh_component.set_material(0, mat)
        a.static_mesh_component.set_visibility(True, False)
unreal.log('FLEXIBLE_DOOR_PREVIEW_READY ' + meshes[0].get_path_name())

