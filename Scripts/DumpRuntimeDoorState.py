import pathlib
import unreal

world = unreal.EditorLevelLibrary.get_game_world()
lines = []
if world:
    actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
    for actor in actors:
        name = actor.get_name()
        label = actor.get_actor_label()
        tags = [str(tag) for tag in actor.tags]
        haystack = " ".join([name, label] + tags).lower()
        if "door" not in haystack and "garage" not in haystack:
            continue
        location = actor.get_actor_location()
        rotation = actor.get_actor_rotation()
        components = actor.get_components_by_class(unreal.PrimitiveComponent)
        collision = []
        for component in components:
            collision.append(
                f"{component.get_name()}:{component.get_collision_enabled()}:{component.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN)}"
            )
        lines.append(
            f"{label} name={name} tags={tags} location={location} rotation={rotation} collision={collision}"
        )

path = pathlib.Path(r"C:\Users\Murat\Projects\InspectionStation\Saved\RuntimeDoorState.txt")
path.write_text("\n".join(lines), encoding="utf-8")
unreal.log(f"DOOR_STATE_DUMPED count={len(lines)} path={path}")
