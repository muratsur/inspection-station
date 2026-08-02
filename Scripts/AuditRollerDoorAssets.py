import unreal


PREFIX = "ROLLER_DOOR_AUDIT"
ROOT = "/Game/InspectionStation/Doors/Roller"


registry = unreal.AssetRegistryHelpers.get_asset_registry()
for asset_data in registry.get_assets_by_path(unreal.Name(ROOT), recursive=True):
    if str(asset_data.asset_class_path.asset_name) != "StaticMesh":
        continue
    mesh = asset_data.get_asset()
    bounds = mesh.get_bounds()
    box = bounds.box_extent
    origin = bounds.origin
    unreal.log(
        f"{PREFIX} name={asset_data.asset_name} "
        f"origin=({origin.x:.3f},{origin.y:.3f},{origin.z:.3f}) "
        f"extent=({box.x:.3f},{box.y:.3f},{box.z:.3f})"
    )

unreal.log(f"{PREFIX} END")
