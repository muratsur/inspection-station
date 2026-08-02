"""Log every editor-level customer car actor and transform."""

import unreal


subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for actor in subsystem.get_all_level_actors():
    class_name = actor.get_class().get_name()
    label = actor.get_actor_label()
    if "Car" in label or "Inspectable" in class_name or "SUV" in class_name:
        unreal.log(
            "EDITOR_CAR_AUDIT "
            f"label={label} class={class_name} location={actor.get_actor_location()} "
            f"hidden={actor.is_hidden_ed()} tags={[str(tag) for tag in actor.tags]}"
        )
