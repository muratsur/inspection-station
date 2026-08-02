"""Restore the two gameplay bay doors to the original visible shop door.

The experimental sectional-door pass left collision controllers in the level
but rendered their panels invisible.  This removes only those generated visual
actors and copies the known-good mesh/material from an untouched shop door.
The inspectable-car Blueprint remains responsible for moving EntryDoor and
ExitDoor vertically during the customer sequence.  The level's legacy
``GarageDoor`` tag controller must stay disabled or both systems fight.
"""

import unreal


GENERATED_PREFIXES = ("SectionalDoorSlat_", "GarageDoorFixedFrame_")
REFERENCE_LABELS = ("SM_Metal_Door_001", "SM_Metal_Door_4", "SM_Metal_Door_5")
DOOR_BASE_Z = 5.66
LEVEL_PATH = "/Game/InspectionStation/Maps/Lvl_Garage"


unreal.EditorLoadingAndSavingUtils.load_map(LEVEL_PATH)
actors_api = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = list(actors_api.get_all_level_actors())

reference = next(
    (actor for label in REFERENCE_LABELS for actor in actors
     if actor.get_actor_label() == label and hasattr(actor, "static_mesh_component")),
    None,
)
if reference is None:
    raise RuntimeError("Could not find an untouched SM_Metal_Door reference actor")

reference_component = reference.static_mesh_component
reference_mesh = reference_component.static_mesh
reference_materials = [
    reference_component.get_material(index)
    for index in range(reference_component.get_num_materials())
]
if reference_mesh is None:
    raise RuntimeError(f"Reference {reference.get_actor_label()} has no static mesh")

removed = []
for actor in actors:
    label = actor.get_actor_label()
    if label.startswith(GENERATED_PREFIXES):
        removed.append(label)
        actors_api.destroy_actor(actor)

doors = []
for actor in list(actors_api.get_all_level_actors()):
    tags = list(actor.tags)
    role = None
    if unreal.Name("EntryDoor") in tags:
        role = "EntryDoor"
    elif unreal.Name("ExitDoor") in tags:
        role = "ExitDoor"
    if role is None or not hasattr(actor, "static_mesh_component"):
        continue

    component = actor.static_mesh_component
    component.set_static_mesh(reference_mesh)
    for index, material in enumerate(reference_materials):
        if material:
            component.set_material(index, material)

    location = actor.get_actor_location()
    actor.set_actor_location(
        unreal.Vector(location.x, location.y, DOOR_BASE_Z), False, False
    )
    actor.set_actor_hidden_in_game(False)
    actor.set_actor_enable_collision(True)
    component.set_visibility(True, True)
    component.set_hidden_in_game(False, True)
    component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    component.set_collision_profile_name("BlockAll")

    # Preserve the role tag used by BP_InspectableCar, but explicitly remove
    # both experimental/legacy controller tags.  Only one system may own the
    # transform or the panel becomes invisible/jitters.
    normalized_tags = [
        tag for tag in tags
        if tag not in (
            unreal.Name("SectionalDoorController"),
            unreal.Name("GarageDoor"),
        )
    ]
    actor.tags = normalized_tags
    doors.append((role, actor.get_actor_label(), actor.get_actor_location()))

if len(doors) != 2:
    raise RuntimeError(f"Expected EntryDoor and ExitDoor, restored {doors}")

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.log(
    f"VISIBLE_GARAGE_DOORS_RESTORED reference={reference.get_actor_label()} "
    f"removed_generated={len(removed)} doors={doors}"
)
