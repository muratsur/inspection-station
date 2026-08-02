"""Capture the active PIE customer's transform and lifecycle state."""

import unreal


OUTPUT_PATH = r"C:\Users\Murat\Projects\InspectionStation\Saved\RuntimeCarState.txt"
CLASS_PATH = "/Game/InspectionStation/Blueprints/BP_InspectableCar.BP_InspectableCar_C"

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
car_class = unreal.load_class(None, CLASS_PATH)
if world is None or car_class is None:
    raise RuntimeError(f"PIE world/class unavailable world={world} class={car_class}")

cars = unreal.GameplayStatics.get_all_actors_of_class(world, car_class)
lines = [f"count={len(cars)} paused={unreal.GameplayStatics.is_game_paused(world)}"]
for car in cars:
    location = car.get_actor_location()
    rotation = car.get_actor_rotation()
    values = {}
    for name in ("Phase", "WP", "LaneX", "BayLoc", "DepartTimer", "Resolved", "GameOver", "ShiftEnded"):
        try:
            values[name] = car.get_editor_property(name)
        except Exception as exc:
            values[name] = f"ERROR:{exc}"
    lines.append(
        f"{car.get_name()} location={location} rotation={rotation} state={values}"
    )

with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
    handle.write("\n".join(lines))

unreal.log(f"RUNTIME_CAR_STATE_WRITTEN {OUTPUT_PATH} {lines}")
