"""Log BP_InspectableCar component attachment, transform, and collision state."""

import unreal


PREFIX = "VEHICLE_COMPONENT_AUDIT"


def log(message):
    unreal.log(f"{PREFIX} {message}")


blueprint = unreal.load_asset("/Game/InspectionStation/Blueprints/BP_InspectableCar")
generated_class = blueprint.generated_class()
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
instances = [
    actor
    for actor in actor_subsystem.get_all_level_actors()
    if actor.get_class() == generated_class
]
default_object = instances[0] if instances else unreal.get_default_object(generated_class)

log(
    f"BEGIN class={generated_class.get_name()} source={default_object.get_name()} "
    f"instance_count={len(instances)}"
)
for component in default_object.get_components_by_class(unreal.ActorComponent):
    name = component.get_name()
    class_name = component.get_class().get_name()
    tags = [str(tag) for tag in component.component_tags]
    fields = [
        f"name={name!r}",
        f"class={class_name!r}",
        f"tags={tags!r}",
    ]

    if isinstance(component, unreal.SceneComponent):
        parent = component.get_attach_parent()
        transform = component.get_relative_transform()
        location = transform.translation
        rotation = transform.rotation.rotator()
        scale = transform.scale3d
        fields.extend(
            (
                f"parent={parent.get_name()!r}" if parent else "parent=None",
                f"socket={str(component.get_attach_socket_name())!r}",
                f"location=({location.x:.2f},{location.y:.2f},{location.z:.2f})",
                f"rotation=({rotation.pitch:.2f},{rotation.yaw:.2f},{rotation.roll:.2f})",
                f"scale=({scale.x:.3f},{scale.y:.3f},{scale.z:.3f})",
            )
        )

    if isinstance(component, unreal.PrimitiveComponent):
        fields.extend(
            (
                f"collision_enabled={component.get_collision_enabled()}",
                f"collision_profile={component.get_collision_profile_name()}",
                f"pawn_response={component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN)}",
                f"visibility_response={component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY)}",
                f"overlaps={component.generate_overlap_events}",
                f"simulate_physics={component.is_simulating_physics()}",
            )
        )

    if isinstance(component, unreal.BoxComponent):
        extent = component.get_unscaled_box_extent()
        fields.append(f"box_extent=({extent.x:.2f},{extent.y:.2f},{extent.z:.2f})")

    log("COMPONENT " + " ".join(fields))

log("END")
