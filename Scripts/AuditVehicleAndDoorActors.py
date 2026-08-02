"""Log placed vehicle-like actors and authored garage-door actors with transforms."""

import unreal


actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

for actor in actor_subsystem.get_all_level_actors():
    label = actor.get_actor_label()
    tags = [str(tag) for tag in actor.tags]
    mesh_path = ""
    component = getattr(actor, "static_mesh_component", None)
    if component is not None and component.static_mesh is not None:
        mesh_path = component.static_mesh.get_path_name()

    searchable = " ".join([label, actor.get_class().get_name(), mesh_path, *tags]).lower()
    if any(token in searchable for token in ("car", "vehicle", "suv", "door", "entry", "exit")):
        location = actor.get_actor_location()
        rotation = actor.get_actor_rotation()
        unreal.log(
            "FLOW_ACTOR "
            f"label={label!r} class={actor.get_class().get_name()!r} "
            f"location=({location.x:.1f},{location.y:.1f},{location.z:.1f}) "
            f"rotation=({rotation.pitch:.1f},{rotation.yaw:.1f},{rotation.roll:.1f}) "
            f"tags={tags!r} mesh={mesh_path!r}"
        )

unreal.log("FLOW_ACTOR_AUDIT_COMPLETE")
