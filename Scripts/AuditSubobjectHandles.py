"""Log Blueprint subobject names and returned objects."""

import unreal

blueprint = unreal.load_asset("/Game/InspectionStation/Blueprints/BP_InspectableCar")
subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
library = unreal.SubobjectDataBlueprintFunctionLibrary
handles = subsystem.k2_gather_subobject_data_for_blueprint(blueprint)

for index, handle in enumerate(handles):
    data_from_handle = library.get_data(handle)
    data_from_subsystem = subsystem.k2_find_subobject_data_from_handle(handle)
    values = {}
    for label, data in (("library", data_from_handle), ("subsystem", data_from_subsystem)):
        for getter in ("get_name", "get_display_name", "get_variable_name", "get_object", "get_object_for_blueprint", "get_associated_object"):
            try:
                function = getattr(library, getter)
                if getter == "get_object_for_blueprint":
                    value = function(data, blueprint)
                else:
                    value = function(data)
                values[f"{label}_{getter}"] = str(value)
            except Exception as error:
                values[f"{label}_{getter}"] = f"ERR:{error}"
    unreal.log(f"SUBOBJECT_AUDIT index={index} values={values}")
