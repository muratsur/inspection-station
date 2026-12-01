"""Which retired underbody components can be deleted without breaking the car blueprint's compile?

Works on throwaway duplicates under /Game/Temp so the real asset is never modified: duplicate, delete
one component, compile, report, drop the duplicate. Prints ANCHOR_TEST lines.
"""
import sys
from pathlib import Path
import unreal as u

CAR = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
TEMP_DIR = "/Game/Temp"
RETIRED = ("ExhaustBendFront", "ExhaustBendRear", "ExhaustRepair", "ExhaustTube",
           "FrameRailL", "FrameRailLBay")

sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
lib = u.SubobjectDataBlueprintFunctionLibrary
alb = u.EditorAssetLibrary

for index, name in enumerate(RETIRED):
    dup_path = "%s/BP_AnchorTest%d" % (TEMP_DIR, index)
    if alb.does_asset_exist(dup_path):
        alb.delete_asset(dup_path)
    if not alb.duplicate_asset(CAR, dup_path):
        print("ANCHOR_TEST %s duplicate_failed" % name)
        continue
    bp = u.load_asset(dup_path)
    handles = {str(lib.get_variable_name(lib.get_data(h))): h
               for h in sub.k2_gather_subobject_data_for_blueprint(bp)}
    handle = handles.get(name)
    if not handle:
        print("ANCHOR_TEST %s missing_in_copy" % name)
        alb.delete_asset(dup_path)
        continue
    ctx = sub.k2_gather_subobject_data_for_blueprint(bp)[0]
    try:
        removed = sub.delete_subobject(ctx, handle, bp)
    except Exception as err:
        print("ANCHOR_TEST %s delete_failed %s" % (name, repr(err)[:120]))
        alb.delete_asset(dup_path)
        continue
    status = u.BlueprintEditorLibrary.compile_blueprint(bp)
    print("ANCHOR_TEST %s removed=%s compile=%s" % (name, removed, str(status).split(".")[-1]))
    alb.delete_asset(dup_path)

# And all six at once, which is what a real cleanup would do.
dup_path = "%s/BP_AnchorTestAll" % TEMP_DIR
if alb.does_asset_exist(dup_path):
    alb.delete_asset(dup_path)
alb.duplicate_asset(CAR, dup_path)
bp = u.load_asset(dup_path)
handles = {str(lib.get_variable_name(lib.get_data(h))): h
           for h in sub.k2_gather_subobject_data_for_blueprint(bp)}
ctx = sub.k2_gather_subobject_data_for_blueprint(bp)[0]
removed = 0
for name in RETIRED:
    if name in handles:
        try:
            removed += sub.delete_subobject(ctx, handles[name], bp)
        except Exception as err:
            print("ANCHOR_TEST_ALL_FAIL %s %s" % (name, repr(err)[:120]))
status = u.BlueprintEditorLibrary.compile_blueprint(bp)
print("ANCHOR_TEST_ALL removed=%d compile=%s" % (removed, str(status).split(".")[-1]))
alb.delete_asset(dup_path)
print("ANCHOR_TEST_DONE")
u.SystemLibrary.quit_editor()
