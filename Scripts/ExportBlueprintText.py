"""Export the assets whose graph nodes cannot be read from Python to text, for offline parsing.

Graph nodes are unreachable in this engine build (EdGraph exposes no node members), so references
held by blueprints are found by exporting to .T3D and reading the text. The export process dies on
shutdown after writing, so this only exports: parse with Scripts/ParseAnchorNodes.py.
"""
import unreal as u

OUT = "D:/Projects/InspectionStation/Saved/Underbody/text"
ASSETS = ("/Game/InspectionStation/Blueprints/BP_InspectableCar",
          "/Game/InspectionStation/UI/WBP_HUD")

tools = u.AssetToolsHelpers.get_asset_tools()
for asset in ASSETS:
    # export_assets returns nothing useful; the .T3D files are the result, so report the folder.
    tools.export_assets([asset], OUT)
    print("EXPORT_TEXT %s out=%s" % (asset.rsplit("/", 1)[-1], OUT))
u.SystemLibrary.quit_editor()
