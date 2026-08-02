"""Place the single authoritative customer car at the outside staging point."""

import unreal


CAR_LABEL = "InspectableCar"
OUTSIDE_LOCATION = unreal.Vector(450.0, 4500.0, 46.0)
ARRIVAL_ROTATION = unreal.Rotator(0.0, -90.0, 0.0)

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
car = next((actor for actor in actors if actor.get_actor_label() == CAR_LABEL), None)
if car is None:
    raise RuntimeError(f"Missing level actor: {CAR_LABEL}")
if car.get_class().get_name() != "BP_InspectableCar_C":
    raise RuntimeError(f"Unexpected class for {CAR_LABEL}: {car.get_class().get_name()}")

car.tags = [
    unreal.Name("AuthoritativeCar"),
    unreal.Name("QueueCar"),
    unreal.Name("ExitCar"),
]
car.set_actor_location(OUTSIDE_LOCATION, False, True)
car.set_actor_rotation(ARRIVAL_ROTATION, True)
car.set_actor_hidden_in_game(False)
car.set_actor_enable_collision(True)

if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level():
    raise RuntimeError("Failed to save current level")

unreal.log(
    "AUTHORITATIVE_CAR_OUTSIDE_STAGING "
    f"location=({OUTSIDE_LOCATION.x},{OUTSIDE_LOCATION.y},{OUTSIDE_LOCATION.z})"
)
