"""Invoke ResetCar on the live PIE car and record the resulting state."""

import unreal


world = unreal.EditorLevelLibrary.get_game_world()
car_class = unreal.load_class(
    None,
    "/Game/InspectionStation/Blueprints/BP_InspectableCar.BP_InspectableCar_C",
)
cars = unreal.GameplayStatics.get_all_actors_of_class(world, car_class)
lines = []
for car in cars:
    before = car.get_actor_location()
    car.call_method("ResetCar")
    after = car.get_actor_location()
    lines.append(f"before={before} after={after}")

path = unreal.Paths.project_saved_dir() + "RuntimeResetCarTest.txt"
unreal.SystemLibrary.save_string_to_file("\n".join(lines), path)
unreal.log(f"RUNTIME_RESET_CAR_TEST {lines}")
