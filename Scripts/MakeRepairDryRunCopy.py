"""Duplicate BP_InspectableCar so the repair-anchor removal can be dry-run without touching it.

Compares the source's and the copy's component trees by name, because the raw handle count from
k2_gather_subobject_data_for_blueprint is not a component count (290 handles, 146 parts, for both).
"""
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from subobject_census import census

SOURCE = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
COPY = "/Game/Temp/BP_InspectableCar_RepairDryRun"

lib = u.EditorAssetLibrary
source = u.load_asset(SOURCE)
if source is None:
    print("DUPLICATE_FAIL source did not load: %s" % SOURCE)
    u.SystemLibrary.quit_editor()
    sys.exit(1)
source_tree = census(source, "source")

lib.make_directory("/Game/Temp")
if lib.does_asset_exist(COPY):
    lib.delete_asset(COPY)
# duplicate_asset returns an object whose truth value is not the outcome; check the asset exists.
lib.duplicate_asset(SOURCE, COPY)
if not lib.does_asset_exist(COPY):
    print("DUPLICATE_FAIL the copy was not created; nothing to dry-run")
    u.SystemLibrary.quit_editor()
    sys.exit(1)
copy = u.load_asset(COPY)
copy_tree = census(copy, "copy")

missing = sorted(source_tree.names - copy_tree.names)
extra = sorted(copy_tree.names - source_tree.names)
print("DUPLICATE_COPY exists=True")
print("DUPLICATE_COMPONENTS source_unique=%d copy_unique=%d match=%s"
      % (len(source_tree.names), len(copy_tree.names), not missing and not extra))
print("DUPLICATE_NAMES missing=%s extra=%s" % (missing[:6] or "none", extra[:6] or "none"))
print("DUPLICATE_ANCHOR %s" % ("ExhaustRepair" in copy_tree.names))
print("DUPLICATE_SAVED %s" % lib.save_loaded_asset(copy, False))
u.SystemLibrary.quit_editor()
