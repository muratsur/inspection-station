import pathlib
import unreal

world = unreal.EditorLevelLibrary.get_game_world()
lines = []
if world:
    pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
    controller = unreal.GameplayStatics.get_player_controller(world, 0)
    game_mode = unreal.GameplayStatics.get_game_mode(world)
    for label, obj in (("pawn", pawn), ("controller", controller), ("game_mode", game_mode)):
        if obj:
            location = obj.get_actor_location() if isinstance(obj, unreal.Actor) else None
            lines.append(f"{label} name={obj.get_name()} class={obj.get_class().get_path_name()} location={location}")

path = pathlib.Path(r"C:\Users\Murat\Projects\InspectionStation\Saved\RuntimePlayerState.txt")
path.write_text("\n".join(lines), encoding="utf-8")
unreal.log(f"RUNTIME_PLAYER_STATE_DUMPED path={path}")
