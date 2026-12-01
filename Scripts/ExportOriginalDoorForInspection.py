"""Export a temporary copy of the authored door mesh for topology inspection."""
import unreal
task = unreal.AssetExportTask()
task.object = unreal.load_asset('/Game/Tire_Repair_Shop/Meshes/Props/SM_MetalDoor')
task.filename = 'D:/Projects/InspectionStation/Saved/OriginalGarageDoorInspection.fbx'
task.automated = True
task.prompt = False
task.replace_identical = True
if not unreal.Exporter.run_asset_export_task(task):
    raise RuntimeError('Door mesh export failed')
unreal.log('ORIGINAL_DOOR_INSPECTION_EXPORTED')
