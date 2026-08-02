import unreal


PREFIX = "CORE_RELIABILITY_AUDIT"
KEYWORDS = ("car", "vehicle", "customer", "shift", "manager", "door", "garage", "inspect")


def log(message):
    unreal.log(f"{PREFIX} {message}")


actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = list(actor_subsystem.get_all_level_actors())
log(f"BEGIN actor_count={len(actors)}")

for actor in actors:
    label = actor.get_actor_label()
    class_name = actor.get_class().get_name()
    tags = [str(tag) for tag in list(actor.tags)]
    searchable = " ".join((label, class_name, *tags)).lower()
    if any(keyword in searchable for keyword in KEYWORDS):
        location = actor.get_actor_location()
        rotation = actor.get_actor_rotation()
        log(
            "ACTOR "
            f"label={label!r} class={class_name!r} tags={tags!r} "
            f"location=({location.x:.2f},{location.y:.2f},{location.z:.2f}) "
            f"rotation=({rotation.pitch:.2f},{rotation.yaw:.2f},{rotation.roll:.2f}) "
            f"hidden={actor.is_hidden_ed()}"
        )

asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()
blueprints = asset_registry.get_assets_by_path(
    unreal.Name("/Game/InspectionStation/Blueprints"), recursive=True
)
for asset in blueprints:
    log(
        "ASSET "
        f"name={asset.asset_name} class={asset.asset_class_path.asset_name} "
        f"path={asset.package_name}"
    )

world = unreal.EditorLevelLibrary.get_editor_world()
world_settings = world.get_world_settings()
log(
    "WORLD "
    f"name={world.get_name()} settings={world_settings.get_class().get_name()} "
    f"default_game_mode={world_settings.default_game_mode}"
)
log("END")
