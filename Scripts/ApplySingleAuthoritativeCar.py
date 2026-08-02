import unreal


AUTHORITATIVE_LABEL = "InspectableCar"
LEGACY_LABELS = ("QueueCarSK", "ExitCar")
QUEUE_LOCATION = unreal.Vector(760.0, 1550.0, 0.0)
QUEUE_ROTATION = unreal.Rotator(0.0, -90.0, 0.0)


actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = list(actor_subsystem.get_all_level_actors())
by_label = {actor.get_actor_label(): actor for actor in actors}

car = by_label.get(AUTHORITATIVE_LABEL)
if car is None:
    raise RuntimeError(f"Missing authoritative car actor: {AUTHORITATIVE_LABEL}")
if car.get_class().get_name() != "BP_InspectableCar_C":
    raise RuntimeError(
        f"{AUTHORITATIVE_LABEL} is {car.get_class().get_name()}, expected BP_InspectableCar_C"
    )

# The Level Blueprint already looks up QueueCar and ExitCar by tag. Point both
# references at the same BP_InspectableCar instance so arrival, inspection and
# departure can no longer swap between unrelated visible actors.
car.tags = [
    unreal.Name("AuthoritativeCar"),
    unreal.Name("QueueCar"),
    unreal.Name("ExitCar"),
]
car.set_actor_location(QUEUE_LOCATION, False, False)
car.set_actor_rotation(QUEUE_ROTATION, False)
car.set_actor_hidden_in_game(False)
car.set_actor_enable_collision(True)

retired = []
for label in LEGACY_LABELS:
    actor = by_label.get(label)
    if actor is None:
        continue
    actor.tags = [unreal.Name("LegacyVehicleDisabled")]
    actor.set_actor_hidden_in_game(True)
    actor.set_actor_enable_collision(False)
    location = actor.get_actor_location()
    actor.set_actor_location(unreal.Vector(location.x, location.y, -10000.0), False, False)
    retired.append(label)

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.log(
    "SINGLE_AUTHORITATIVE_CAR_APPLIED "
    f"actor={car.get_actor_label()} tags={[str(tag) for tag in car.tags]} "
    f"queue=({QUEUE_LOCATION.x},{QUEUE_LOCATION.y},{QUEUE_LOCATION.z}) "
    f"retired={retired}"
)
