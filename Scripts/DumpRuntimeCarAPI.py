import pathlib
import unreal

world = unreal.EditorLevelLibrary.get_game_world()
car_class = unreal.load_class(None, "/Game/InspectionStation/Blueprints/BP_InspectableCar.BP_InspectableCar_C")
cars = unreal.GameplayStatics.get_all_actors_of_class(world, car_class) if world and car_class else []
lines = []
for car in cars:
    for name in sorted(dir(car)):
        lowered = name.lower()
        if any(token in lowered for token in ("phase", "depart", "leave", "exit", "decision", "resolve", "reset", "pass", "accuse")):
            try:
                value = getattr(car, name)
                lines.append(f"{name} callable={callable(value)} value={value}")
            except Exception as exc:
                lines.append(f"{name} ERROR {exc}")

path = pathlib.Path(r"C:\Users\Murat\Projects\InspectionStation\Saved\RuntimeCarAPI.txt")
path.write_text("\n".join(lines), encoding="utf-8")
unreal.log(f"RUNTIME_CAR_API_DUMPED count={len(lines)} path={path}")
