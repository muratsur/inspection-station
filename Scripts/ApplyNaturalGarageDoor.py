import unreal


PANEL_MATERIAL = "/Game/InspectionStation/Doors/M_GarageDoorSectionalPanelV5"
FRAME_MATERIAL = "/Game/InspectionStation/Doors/M_GarageDoorFixedFrameV5"
BASE_COLOR = "/Game/Tire_Repair_Shop/Textures/T_MetalDoor_B"
NORMAL = "/Game/Tire_Repair_Shop/Textures/T_MetalDoor_N"
ORM = "/Game/Tire_Repair_Shop/Textures/T_MetalDoor_ORM"
FIXED_PREFIX = "GarageDoorFixedFrame_"


def custom_input(name):
    value = unreal.CustomInput()
    value.set_editor_property("input_name", unreal.Name(name))
    return value


def make_texture_sample(material, texture_path, x, y, sampler_type=None):
    sample = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionTextureSample, x, y
    )
    sample.set_editor_property("texture", unreal.load_asset(texture_path))
    if sampler_type is not None:
        sample.set_editor_property("sampler_type", sampler_type)
    return sample


def create_textured_material(asset_path):
    package_path, asset_name = asset_path.rsplit("/", 1)
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name, package_path, unreal.Material, unreal.MaterialFactoryNew()
    )
    if not material:
        raise RuntimeError(f"Could not create {asset_path}")

    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    material.set_editor_property("opacity_mask_clip_value", 0.5)
    material.set_editor_property("two_sided", True)

    uv = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionTextureCoordinate, -1050, -260
    )
    base = make_texture_sample(material, BASE_COLOR, -760, -440)
    normal = make_texture_sample(
        material, NORMAL, -760, -150, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    )
    orm = make_texture_sample(material, ORM, -760, 140)
    for sample in (base, normal, orm):
        unreal.MaterialEditingLibrary.connect_material_expressions(uv, "", sample, "UVs")
    unreal.MaterialEditingLibrary.connect_material_property(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    unreal.MaterialEditingLibrary.connect_material_property(normal, "RGB", unreal.MaterialProperty.MP_NORMAL)
    unreal.MaterialEditingLibrary.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    unreal.MaterialEditingLibrary.connect_material_property(orm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    unreal.MaterialEditingLibrary.connect_material_property(orm, "B", unreal.MaterialProperty.MP_METALLIC)
    return material


def make_mask(material, invert=False):
    local_position = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionPreSkinnedPosition, -910, 430
    )
    vertex_interpolator = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionVertexInterpolator, -690, 430
    )
    mask = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionCustom, -410, 430
    )
    mask.set_editor_property("description", "Separate moving panel from fixed frame")
    mask.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    mask.set_editor_property("inputs", [custom_input("Local")])
    panel_result = "0.0" if invert else "1.0"
    frame_result = "1.0" if invert else "0.0"
    mask.set_editor_property(
        "code",
        f"return (Local.y < 35.0 && abs(Local.x) < 118.0) ? {panel_result} : {frame_result};",
    )
    connected = unreal.MaterialEditingLibrary.connect_material_expressions(
        local_position, "", vertex_interpolator, ""
    )
    if not connected:
        raise RuntimeError("Could not connect pre-skinned position to VertexInterpolator")
    unreal.MaterialEditingLibrary.connect_material_expressions(
        vertex_interpolator, "", mask, "Local"
    )
    unreal.MaterialEditingLibrary.connect_material_property(mask, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    return local_position


panel_material = unreal.load_asset(PANEL_MATERIAL)
if not panel_material:
    panel_material = create_textured_material(PANEL_MATERIAL)
    make_mask(panel_material, invert=False)
    panel_local = unreal.MaterialEditingLibrary.create_material_expression(
        panel_material, unreal.MaterialExpressionPreSkinnedPosition, -720, 560
    )
    actor_position = unreal.MaterialEditingLibrary.create_material_expression(
        panel_material, unreal.MaterialExpressionActorPositionWS, -720, 650
    )
    path = unreal.MaterialEditingLibrary.create_material_expression(
        panel_material, unreal.MaterialExpressionCustom, -380, 600
    )
    path.set_editor_property("description", "Vertical, curved, then horizontal sectional path")
    path.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    path.set_editor_property("inputs", [custom_input("Local"), custom_input("ActorPos")])
    path.set_editor_property(
        "code",
        r"""
float progress = max(ActorPos.z - 5.66, 0.0);
float s = Local.z + progress;
float verticalTop = 250.0;
float radius = 70.0;
float quarterArc = radius * 1.57079632679;
float pathY;
float pathZ;
if (s <= verticalTop)
{
    pathY = 0.0;
    pathZ = s;
}
else if (s < verticalTop + quarterArc)
{
    float angle = (s - verticalTop) / radius;
    pathY = radius * (1.0 - cos(angle));
    pathZ = verticalTop + radius * sin(angle);
}
else
{
    pathY = radius + (s - verticalTop - quarterArc);
    pathZ = verticalTop + radius;
}
// Placed door actors use yaw=180: local +Y is world -Y, into the shop.
return float3(0.0, -pathY, pathZ - (Local.z + progress));
""",
    )
    unreal.MaterialEditingLibrary.connect_material_expressions(panel_local, "", path, "Local")
    unreal.MaterialEditingLibrary.connect_material_expressions(actor_position, "", path, "ActorPos")
    unreal.MaterialEditingLibrary.connect_material_property(path, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)

frame_material = unreal.load_asset(FRAME_MATERIAL)
if not frame_material:
    frame_material = create_textured_material(FRAME_MATERIAL)
    make_mask(frame_material, invert=True)

for material in (panel_material, frame_material):
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)

actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = list(actor_subsystem.get_all_level_actors())
fixed_by_label = {
    actor.get_actor_label(): actor
    for actor in actors
    if actor.get_actor_label().startswith(FIXED_PREFIX)
}
changed = []
for door in actors:
    tags = list(door.tags)
    role = None
    if unreal.Name("EntryDoor") in tags:
        role = "Entry"
    elif unreal.Name("ExitDoor") in tags:
        role = "Exit"
    if role is None:
        continue

    # Always leave the authored map in the known closed position.
    location = door.get_actor_location()
    door.set_actor_location(unreal.Vector(location.x, location.y, 5.66), False, False)
    door.tags = [tag for tag in tags if tag != unreal.Name("GarageDoor")]
    door.static_mesh_component.set_material(0, panel_material)
    door.static_mesh_component.set_editor_property("bounds_scale", 3.0)

    fixed_label = FIXED_PREFIX + role
    fixed = fixed_by_label.get(fixed_label)
    if fixed is None:
        fixed = actor_subsystem.spawn_actor_from_class(
            unreal.StaticMeshActor, door.get_actor_location(), door.get_actor_rotation()
        )
        fixed.set_actor_label(fixed_label)
    fixed.set_actor_location(door.get_actor_location(), False, False)
    fixed.set_actor_rotation(door.get_actor_rotation(), False)
    fixed.set_actor_scale3d(door.get_actor_scale3d())
    fixed.static_mesh_component.set_static_mesh(door.static_mesh_component.static_mesh)
    fixed.static_mesh_component.set_material(0, frame_material)
    fixed.static_mesh_component.set_editor_property("bounds_scale", 3.0)
    fixed.tags = [unreal.Name("GarageDoorFixedFrame")]
    changed.append(door.get_actor_label())

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.log("SECTIONAL_GARAGE_DOOR_V2_APPLIED actors=" + ",".join(changed))
