"""Make vehicle panel colliders block the player while preserving inspection traces."""

import unreal


ASSET = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
DOOR_COLLIDERS = {"DoorColFL", "DoorColFR", "DoorColRL", "DoorColRR", "DoorColRD"}


def configure(component):
    before = (
        component.get_collision_enabled(),
        component.get_collision_profile_name(),
        component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN),
        component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY),
    )
    component.modify()
    component.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
    component.set_collision_profile_name("Custom")
    component.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
    component.set_collision_response_to_channel(
        unreal.CollisionChannel.ECC_PAWN, unreal.CollisionResponseType.ECR_BLOCK
    )
    component.set_collision_response_to_channel(
        unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_IGNORE
    )
    component.set_editor_property("generate_overlap_events", False)
    after = (
        component.get_collision_enabled(),
        component.get_collision_profile_name(),
        component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN),
        component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY),
    )
    unreal.log(f"DOOR_COLLISION_FIXED {component.get_name()} before={before} after={after}")


blueprint = unreal.load_asset(ASSET)
subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
library = unreal.SubobjectDataBlueprintFunctionLibrary
handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
changed = []
seen = set()

for handle in handles:
    data = library.get_data(handle)
    component = library.get_object(data)
    variable_name = str(library.get_variable_name(data))
    if component and variable_name in DOOR_COLLIDERS and variable_name not in seen:
        configure(component)
        changed.append(variable_name)
        seen.add(variable_name)

if set(changed) != DOOR_COLLIDERS:
    missing = sorted(DOOR_COLLIDERS - set(changed))
    raise RuntimeError(f"Door collider templates not found: {missing}; changed={changed}")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
if not unreal.EditorAssetLibrary.save_loaded_asset(blueprint, only_if_is_dirty=False):
    raise RuntimeError("BP_InspectableCar did not save")

# Existing level instances may retain per-instance component overrides after a
# template edit. Keep the single authoritative garage car in sync as well.
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
instance_changed = []
for actor in actor_subsystem.get_all_level_actors():
    if actor.get_class() != blueprint.generated_class():
        continue
    actor.modify()
    for component in actor.get_components_by_class(unreal.BoxComponent):
        if component.get_name() in DOOR_COLLIDERS:
            configure(component)
            instance_changed.append(component.get_name())

if set(instance_changed) != DOOR_COLLIDERS:
    raise RuntimeError(f"Placed car door colliders not found: changed={instance_changed}")

if not unreal.EditorLevelLibrary.save_current_level():
    raise RuntimeError("Lvl_Garage did not save")

unreal.log(
    f"DOOR_COLLISION_APPLY_COMPLETE templates={sorted(changed)} "
    f"instances={sorted(instance_changed)}"
)
