"""Connect the extracted original panels to the existing door controllers."""
import unreal

api = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = api.get_all_level_actors()
reference = next(a for a in actors if a.get_actor_label() == 'SM_Metal_Door_001')
mesh = unreal.load_asset('/Game/InspectionStation/Doors/Trial/SM_OriginalPanelDenseTrial')
material = unreal.load_asset('/Game/InspectionStation/Doors/M_GarageDoorSectionalPanelV5')
if not mesh or not material:
    raise RuntimeError('Missing trial panel mesh or material')
for role in ('EntryDoor', 'ExitDoor'):
    controller = next(a for a in actors if unreal.Name(role) in a.tags)
    frame = next(a for a in actors if a.get_actor_label() == 'GarageDoorFixedFrame_' + role)
    pos = controller.get_actor_location()
    controller.set_actor_location(unreal.Vector(pos.x, pos.y, 5.66), False, False)
    controller.static_mesh_component.set_static_mesh(reference.static_mesh_component.static_mesh)
    controller.static_mesh_component.set_material(0, reference.static_mesh_component.get_material(0))
    controller.static_mesh_component.set_visibility(False, False)
    controller.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    panel = api.spawn_actor_from_class(unreal.StaticMeshActor, controller.get_actor_location(), controller.get_actor_rotation())
    panel.set_actor_label('GarageDoorOriginalPanel_' + role)
    panel.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    panel.static_mesh_component.set_static_mesh(mesh)
    panel.static_mesh_component.set_material(0, material)
    panel.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    panel.static_mesh_component.set_editor_property('bounds_scale', 3.0)
    panel.attach_to_actor(controller, unreal.Name(''), unreal.AttachmentRule.KEEP_WORLD,
                          unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
    if panel.get_attach_parent_actor() != controller:
        raise RuntimeError('Could not attach ' + role + ' panel')
    frame.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
unreal.log('ORIGINAL_TRACKED_DOORS_TRIAL_READY')
