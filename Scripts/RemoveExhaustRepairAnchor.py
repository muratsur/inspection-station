"""One-shot removal of the ExhaustRepair anchor from BP_InspectableCar.

Run this only after the four graph nodes listed in EXHAUST-REPAIR-REMOVAL.md have been rewired: it
re-parents the exhaust-repair props to the anchor's parent (CarMesh; it refuses to start unless the
anchor sits at identity, because anything else would move them), deletes the anchor, asserts it is really gone, and saves only if the
blueprint compiles clean. Prints REPAIR_* markers.

Idempotent: with the anchor already gone it reports REPAIR_ALREADY_GONE and changes nothing.

`REPAIR_DRYRUN=1` points it at Scripts/MakeRepairDryRunCopy.py's duplicate instead of the real
blueprint, so the abort path can be exercised safely.
"""
import os
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from subobject_census import census, unique_handles

# The dry-run target is chosen by a flag rather than a path: an /Game/... value passed through Git
# Bash as an environment variable is rewritten into a Windows path, which loads nothing at all.
CAR_REAL = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
CAR_COPY = "/Game/Temp/BP_InspectableCar_RepairDryRun"
CAR = CAR_COPY if os.environ.get("REPAIR_DRYRUN") == "1" else CAR_REAL
ANCHOR = "ExhaustRepair"
ALSO_SURE = ("HangerEar0", "HangerEar1", "HangerFoot0", "HangerFoot1", "HangerReturn0", "HangerReturn1",
             "HangerSaddle0", "HangerSaddle1", "ReplacementSilencer", "StrappedParcel",
             "WeldBead0", "WeldBead1")

sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
lib = u.SubobjectDataBlueprintFunctionLibrary
car = u.load_asset(CAR)
print("REPAIR_TARGET %s" % CAR)
if car is None:
    # A bad path (or an env var rewritten by the shell) loads nothing; without this it looks like an
    # already-clean blueprint instead of a mistake.
    print("REPAIR_ABORT asset did not load: %s" % CAR)
    u.SystemLibrary.quit_editor()
    sys.exit(1)

# Keyed by component name: the raw gather also returns a template and an instance for most nodes
# (290 handles for 146 parts), and both resolve to the same object.
tree = census(car, "target")
handles = tree.by_name
if ANCHOR not in handles:
    print("REPAIR_ALREADY_GONE")
    u.SystemLibrary.quit_editor()
    sys.exit(0)

mine = lib.get_data(handles[ANCHOR])
place = lib.get_object(mine)
if place.relative_location.length() > 0.1 or abs(place.relative_rotation.yaw) > 0.1:
    print("REPAIR_ABORT anchor is placed at %s: re-parenting would move the exhaust case" % place.relative_location)
    u.SystemLibrary.quit_editor()
    sys.exit(1)
up = lib.get_parent_handle(mine)
new_parent = str(lib.get_variable_name(lib.get_data(up)))
print("REPAIR_ANCHOR parent=%s" % new_parent)

children = [name for name, handle in handles.items()
            if name != ANCHOR and str(lib.get_variable_name(
                lib.get_data(lib.get_parent_handle(lib.get_data(handle))))) == ANCHOR]
print("REPAIR_CHILDREN %d %s" % (len(children), " ".join(sorted(children))))
missing = [name for name in ALSO_SURE if name not in children]
if missing:
    print("REPAIR_UNEXPECTED_TREE missing_from_children=%s" % " ".join(sorted(missing)))

moved = []
for name in sorted(children):
    obj = lib.get_object(lib.get_data(handles[name]))
    where = (obj.get_editor_property("relative_location"),
             obj.get_editor_property("relative_rotation"),
             obj.get_editor_property("relative_scale3d"))
    params = u.ReparentSubobjectParams()
    params.set_editor_property("new_parent_handle", handles[new_parent])
    if not sub.reparent_subobject(params, handles[name]):
        print("REPAIR_REPARENT_FAIL %s" % name)
        continue
    obj.set_editor_property("relative_location", where[0])
    obj.set_editor_property("relative_rotation", where[1])
    obj.set_editor_property("relative_scale3d", where[2])
    moved.append(name)
print("REPAIR_REPARENTED %d" % len(moved))

ok = sub.delete_subobject(tree.ctx, handles[ANCHOR], car)
remaining = unique_handles(car)
print("REPAIR_DELETE ok=%s present_after=%s" % (ok, ANCHOR in remaining))
if ANCHOR in remaining:
    print("REPAIR_ABORT anchor survived the delete; nothing saved")
    u.SystemLibrary.quit_editor()
    sys.exit(1)

status = u.BlueprintEditorLibrary.compile_blueprint(car)
clean = str(status).split(".")[-1].startswith("BS_SUCCESS")
print("REPAIR_COMPILE %s" % str(status).split(".")[-1])
if not clean:
    print("REPAIR_ABORT compile failed; nothing saved (rewire the four nodes first)")
    u.SystemLibrary.quit_editor()
    sys.exit(1)

print("REPAIR_SAVED %s" % u.EditorAssetLibrary.save_loaded_asset(car, False))
u.SystemLibrary.quit_editor()
