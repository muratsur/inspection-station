"""Log Blueprint/component-template APIs exposed by this Unreal build."""

import unreal


def matches(obj):
    keys = ("component", "construction", "template", "archetype", "subobject", "default")
    return [name for name in dir(obj) if any(key in name.lower() for key in keys)]


blueprint = unreal.load_asset("/Game/InspectionStation/Blueprints/BP_InspectableCar")
generated_class = blueprint.generated_class()
default_object = unreal.get_default_object(generated_class)
unreal.log(f"BP_COMPONENT_API blueprint={matches(blueprint)}")
unreal.log(f"BP_COMPONENT_API class={matches(generated_class)}")
unreal.log(f"BP_COMPONENT_API cdo={matches(default_object)}")
unreal.log(f"BP_COMPONENT_API subsystem={matches(unreal.SubobjectDataSubsystem)}")
unreal.log(
    "BP_COMPONENT_API function_library="
    + str(matches(unreal.SubobjectDataBlueprintFunctionLibrary))
)
unreal.log(
    "BP_COMPONENT_API function_library_full="
    + str(dir(unreal.SubobjectDataBlueprintFunctionLibrary))
)

subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)
unreal.log(f"BP_COMPONENT_API handles={len(handles)} handle_surface={dir(handles[0]) if handles else []}")
for handle in handles:
    data = subsystem.k2_find_subobject_data_from_handle(handle)
    unreal.log(f"BP_COMPONENT_API data_surface={dir(data)}")
    unreal.log(f"BP_COMPONENT_API data_dict={data.to_dict()}")
