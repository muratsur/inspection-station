"""Return the level to the saved sectional-door state after the panel preview."""
import unreal
api = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = api.get_all_level_actors()
reference = next(a for a in actors if a.get_actor_label() == 'SM_Metal_Door_001')
for a in actors:
    if a.get_actor_label().startswith(('GarageDoorFixedFrame_', 'GarageDoorOriginalPanel_')):
        api.destroy_actor(a)
    elif a.get_actor_label().startswith('SectionalDoorSlat_'):
        a.static_mesh_component.set_visibility(True, False)
    elif any(str(t) in ('EntryDoor', 'ExitDoor') for t in a.tags):
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x, loc.y, 5.66), False, False)
        a.static_mesh_component.set_static_mesh(reference.static_mesh_component.static_mesh)
        a.static_mesh_component.set_material(0, reference.static_mesh_component.get_material(0))
        a.static_mesh_component.set_visibility(False, False)
unreal.log('ORIGINAL_PANEL_TRIAL_REVERTED')
