"""Open the inspectable-car Blueprint for visual lifecycle graph inspection."""

import unreal

blueprint = unreal.load_asset("/Game/InspectionStation/Blueprints/BP_InspectableCar")
unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).open_editor_for_assets([blueprint])
unreal.log("BP_LIFECYCLE_EDITOR_OPEN")
