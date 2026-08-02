"""Make the inspectable vehicle body solid to the player without disturbing traces.

CollisionBox is the Blueprint's runtime-sized vehicle envelope.  It must keep
its existing overlap/trace behavior for inspection and lifecycle logic, but the
Pawn channel must block so an arriving vehicle cannot engulf the inspector.
"""

import unreal


ASSET_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
COMPONENT_NAME = "CollisionBox"
PREFIX = "VEHICLE_BODY_COLLISION"


def log(message):
    unreal.log(f"{PREFIX} {message}")


def configure(component, scope):
    before = component.get_collision_response_to_channel(
        unreal.CollisionChannel.ECC_PAWN
    )
    component.set_collision_response_to_channel(
        unreal.CollisionChannel.ECC_PAWN,
        unreal.CollisionResponseType.ECR_BLOCK,
    )
    component.set_editor_property("generate_overlap_events", True)
    after = component.get_collision_response_to_channel(
        unreal.CollisionChannel.ECC_PAWN
    )
    log(
        f"APPLIED scope={scope} name={component.get_name()} "
        f"enabled={component.get_collision_enabled()} "
        f"profile={component.get_collision_profile_name()} "
        f"pawn_before={before} pawn_after={after} "
        f"visibility={component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY)} "
        f"overlaps={component.get_editor_property('generate_overlap_events')}"
    )


blueprint = unreal.load_asset(ASSET_PATH)
if blueprint is None:
    raise RuntimeError(f"Missing Blueprint: {ASSET_PATH}")

subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
template_found = False
for handle in handles:
    data = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(handle)
    name = str(unreal.SubobjectDataBlueprintFunctionLibrary.get_variable_name(data))
    if name != COMPONENT_NAME:
        continue
    component = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
    configure(component, "template")
    template_found = True

if not template_found:
    raise RuntimeError(f"Missing component template: {COMPONENT_NAME}")

unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
unreal.EditorAssetLibrary.save_loaded_asset(blueprint, only_if_is_dirty=False)

generated_class = unreal.load_object(None, f"{ASSET_PATH}.{blueprint.get_name()}_C")
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
instance_count = 0
for actor in actors:
    if not actor.is_a(generated_class):
        continue
    for component in actor.get_components_by_class(unreal.BoxComponent):
        if component.get_name() == COMPONENT_NAME:
            configure(component, f"instance:{actor.get_actor_label()}")
            instance_count += 1

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
log(f"COMPLETE template={template_found} instances={instance_count}")
