import unreal

world = unreal.EditorLevelLibrary.get_game_world()
car_class = unreal.load_class(None, "/Game/InspectionStation/Blueprints/BP_InspectableCar.BP_InspectableCar_C")
cars = unreal.GameplayStatics.get_all_actors_of_class(world, car_class) if world and car_class else []
for car in cars:
    car.set_editor_property("Phase", 2)
    car.set_editor_property("WP", 0)
    unreal.log(f"RUNTIME_DEPARTURE_TRIGGERED car={car.get_name()}")
