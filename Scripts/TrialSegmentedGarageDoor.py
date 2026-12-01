import unreal


SLAT_ROOT = "/Game/InspectionStation/Doors/Roller"
VISUAL_MATERIAL_PATH = "/Game/InspectionStation/Doors/M_SegmentedGarageDoorSlat"
COLLISION_MATERIAL_PATH = "/Game/InspectionStation/Doors/M_GarageDoorCollisionOnly"
LEVEL_PATH = "/Game/InspectionStation/Maps/Lvl_Garage"
VISUAL_PREFIX = "SectionalDoorSlat_"
DOOR_BASE_Z = 5.66
SLAT_SCALE_X = 82.1
SLAT_SCALE_YZ = 100.0


def custom_input(name):
    value = unreal.CustomInput()
    value.set_editor_property("input_name", unreal.Name(name))
    return value


def create_visual_material():
    package_path, asset_name = VISUAL_MATERIAL_PATH.rsplit("/", 1)
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name, package_path, unreal.Material, unreal.MaterialFactoryNew()
    )
    if not material:
        raise RuntimeError(f"Could not create {VISUAL_MATERIAL_PATH}")
    material.set_editor_property("two_sided", True)

    color = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -600, -260
    )
    color.set_editor_property("constant", unreal.LinearColor(0.18, 0.20, 0.22, 1.0))
    roughness = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -600, -110
    )
    roughness.set_editor_property("r", 0.32)
    metallic = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -600, 20
    )
    metallic.set_editor_property("r", 0.85)
    unreal.MaterialEditingLibrary.connect_material_property(
        color, "", unreal.MaterialProperty.MP_BASE_COLOR
    )
    unreal.MaterialEditingLibrary.connect_material_property(
        roughness, "", unreal.MaterialProperty.MP_ROUGHNESS
    )
    unreal.MaterialEditingLibrary.connect_material_property(
        metallic, "", unreal.MaterialProperty.MP_METALLIC
    )

    local_position = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionPreSkinnedPosition, -620, 240
    )
    actor_position = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionActorPositionWS, -620, 350
    )
    path = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionCustom, -300, 280
    )
    path.set_editor_property("description", "Rigid slats follow vertical, curved, overhead track")
    path.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    path.set_editor_property("inputs", [custom_input("Local"), custom_input("ActorPos")])
    path.set_editor_property(
        "code",
        r"""
float progress = max(ActorPos.z - 5.66, 0.0);
float authoredHeight = Local.y * 100.0;
float s = authoredHeight + progress;
float verticalTop = 250.0;
float radius = 70.0;
float quarterArc = radius * 1.57079632679;
float pathY = 0.0;
float pathZ = s;
if (s > verticalTop && s < verticalTop + quarterArc)
{
    float angle = (s - verticalTop) / radius;
    pathY = radius * (1.0 - cos(angle));
    pathZ = verticalTop + radius * sin(angle);
}
else if (s >= verticalTop + quarterArc)
{
    pathY = radius + (s - verticalTop - quarterArc);
    pathZ = verticalTop + radius;
}
float currentWorldZ = ActorPos.z + authoredHeight;
float desiredWorldZ = 5.66 + pathZ;
return float3(0.0, -pathY, desiredWorldZ - currentWorldZ);
""",
    )
    unreal.MaterialEditingLibrary.connect_material_expressions(
        local_position, "", path, "Local"
    )
    unreal.MaterialEditingLibrary.connect_material_expressions(
        actor_position, "", path, "ActorPos"
    )
    unreal.MaterialEditingLibrary.connect_material_property(
        path, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET
    )
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def create_collision_only_material():
    package_path, asset_name = COLLISION_MATERIAL_PATH.rsplit("/", 1)
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name, package_path, unreal.Material, unreal.MaterialFactoryNew()
    )
    if not material:
        raise RuntimeError(f"Could not create {COLLISION_MATERIAL_PATH}")
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    zero = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -250, 0
    )
    zero.set_editor_property("r", 0.0)
    unreal.MaterialEditingLibrary.connect_material_property(
        zero, "", unreal.MaterialProperty.MP_OPACITY_MASK
    )
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


visual_material = unreal.load_asset(VISUAL_MATERIAL_PATH) or create_visual_material()
collision_material = unreal.load_asset(COLLISION_MATERIAL_PATH) or create_collision_only_material()

slat_paths = [f"{SLAT_ROOT}/SM_Roller_gartentor_part"] + [
    f"{SLAT_ROOT}/SM_Roller_gartentor_part_{index:03d}" for index in range(1, 16)
]
slat_meshes = [unreal.load_asset(path) for path in slat_paths]
if any(mesh is None for mesh in slat_meshes):
    missing = [path for path, mesh in zip(slat_paths, slat_meshes) if mesh is None]
    raise RuntimeError(f"Missing roller door slat assets: {missing}")

# Keep current editor world for a temporary visual test
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = list(actor_subsystem.get_all_level_actors())
for actor in actors:
    if actor.get_actor_label().startswith(VISUAL_PREFIX):
        actor_subsystem.destroy_actor(actor)

actors = list(actor_subsystem.get_all_level_actors())
doors = []
for actor in actors:
    tags = list(actor.tags)
    if unreal.Name("EntryDoor") in tags:
        doors.append(("Entry", actor))
    elif unreal.Name("ExitDoor") in tags:
        doors.append(("Exit", actor))

created = []
for role, controller in doors:
    controller_location = controller.get_actor_location()
    controller.set_actor_location(
        unreal.Vector(controller_location.x, controller_location.y, DOOR_BASE_Z),
        False,
        False,
    )
    controller.static_mesh_component.set_material(0, collision_material)
    controller.set_actor_hidden_in_game(False)
    controller.set_actor_enable_collision(True)

    for index, mesh in enumerate(slat_meshes):
        slat = actor_subsystem.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(controller_location.x, controller_location.y, DOOR_BASE_Z),
            unreal.Rotator(90.0, 0.0, 0.0),
        )
        slat.set_actor_label(f"{VISUAL_PREFIX}{role}_{index:02d}")
        slat.set_actor_scale3d(
            unreal.Vector(SLAT_SCALE_X, SLAT_SCALE_YZ, SLAT_SCALE_YZ)
        )
        slat.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        slat.static_mesh_component.set_static_mesh(mesh)
        slat.static_mesh_component.set_material(0, visual_material)
        slat.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        slat.static_mesh_component.set_editor_property("bounds_scale", 4.0)
        slat.tags = [unreal.Name("SectionalDoorVisual"), unreal.Name(role + "DoorVisual")]
        slat.attach_to_actor(
            controller,
            unreal.Name(""),
            unreal.AttachmentRule.KEEP_WORLD,
            unreal.AttachmentRule.KEEP_WORLD,
            unreal.AttachmentRule.KEEP_WORLD,
            False,
        )
        created.append(slat.get_actor_label())

# Temporary test: do not save
unreal.log(
    f"SEGMENTED_GARAGE_DOOR_APPLIED doors={[role for role, _ in doors]} "
    f"slats={len(created)} collision_controllers={len(doors)}"
)


