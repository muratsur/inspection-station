"""Validate and save the sectional door setup tested in the editor."""
import unreal

api = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = api.get_all_level_actors()
for role, prefix in [('EntryDoor', 'SectionalDoorSlat_Entry_'), ('ExitDoor', 'SectionalDoorSlat_Exit_')]:
    door = next(a for a in actors if unreal.Name(role) in a.tags)
    sections = [a for a in actors if a.get_actor_label().startswith(prefix)]
    if len(sections) != 16:
        raise RuntimeError(f'{role}: expected 16 sections, got {len(sections)}')
    if abs(door.get_actor_location().z - 5.66) > 0.01:
        raise RuntimeError(f'{role}: controller was left open')
    if any(s.get_attach_parent_actor() != door for s in sections):
        raise RuntimeError(f'{role}: a section is not attached to its controller')
    if any(s.static_mesh_component.get_editor_property('mobility') != unreal.ComponentMobility.MOVABLE for s in sections):
        raise RuntimeError(f'{role}: a section is not movable')
    if any('M_SegmentedGarageDoorSlatTall' not in s.static_mesh_component.get_material(0).get_path_name() for s in sections):
        raise RuntimeError(f'{role}: unexpected section material')
    if door.static_mesh_component.is_visible():
        raise RuntimeError(f'{role}: original door mesh is still visible')
if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level():
    raise RuntimeError('Could not save level')
unreal.log('SECTIONAL_DOORS_VALIDATED_AND_SAVED entry=16 exit=16')
