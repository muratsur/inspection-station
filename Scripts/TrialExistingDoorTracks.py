"""Preview the authored garage-door track as a stationary visual."""
import unreal

api = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = api.get_all_level_actors()
material = unreal.load_asset('/Game/InspectionStation/Doors/M_GarageDoorFixedFrameV5')
if not material:
    raise RuntimeError('Missing frame material')
for role in ('EntryDoor', 'ExitDoor'):
    controller = next(a for a in actors if unreal.Name(role) in a.tags)
    frame = api.spawn_actor_from_class(unreal.StaticMeshActor, controller.get_actor_location(), controller.get_actor_rotation())
    frame.set_actor_label('GarageDoorFixedFrame_' + role)
    frame.set_actor_scale3d(controller.get_actor_scale3d())
    frame.static_mesh_component.set_static_mesh(controller.static_mesh_component.static_mesh)
    frame.static_mesh_component.set_material(0, material)
    frame.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    unreal.log('TRACK_TRIAL ' + frame.get_actor_label())
