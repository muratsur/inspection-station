"""Where does BP_InspectableCar keep its reference to ExhaustRepair? Structure first.

ExhaustRepair is a bare SceneComponent, so it is either a parent in the component tree or held by a
property that plain reflection hides. This prints the SCS parent of every component under the
underbody group, every component whose template has ExhaustRepair as its attach parent, and a census
of node classes so a later scan knows what node kinds the blueprint actually contains.
"""
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))

CAR = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
TARGET = "ExhaustRepair"

sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
lib = u.SubobjectDataBlueprintFunctionLibrary
bp = u.load_asset(CAR)
handles = {str(lib.get_variable_name(lib.get_data(h))): h
           for h in sub.k2_gather_subobject_data_for_blueprint(bp)}


def parent_of(name):
    data = lib.get_data(handles[name])
    up = lib.get_parent_handle(data)
    return str(lib.get_variable_name(lib.get_data(up))) if up is not None else None


children = []
for name in sorted(handles):
    if name == TARGET:
        continue
    try:
        up = parent_of(name)
    except Exception:
        continue
    if up == TARGET:
        children.append(name)
print("ANCHOR_TREE children_of_%s=%s" % (TARGET, children or "none"))
print("ANCHOR_TREE target_parent=%s" % parent_of(TARGET))

# Templates whose attach parent is the target template.
target_obj = lib.get_object(lib.get_data(handles[TARGET]))
seen = 0
for name, handle in sorted(handles.items()):
    obj = lib.get_object(lib.get_data(handle))
    if obj is None:
        continue
    for attr in ("attach_parent", "attach_socket_name", "attach_children"):
        try:
            value = obj.get_editor_property(attr)
        except Exception:
            continue
        items = value if isinstance(value, (list, tuple)) else [value]
        for item in items:
            if item is not None and hasattr(item, "get_name") and item.get_name() == target_obj.get_name():
                seen += 1
                print("ANCHOR_TREE component=%s %s=%s" % (name, attr, item.get_name()))
print("ANCHOR_TREE attach_hits=%d" % seen)

census = {}
for graph in u.BlueprintEditorLibrary.list_graphs(bp):
    try:
        nodes = graph.get_editor_property("nodes") or []
    except Exception:
        continue
    for node in nodes:
        try:
            cls = node.get_class().get_name()
        except Exception:
            continue
        census[cls] = census.get(cls, 0) + 1
for cls, count in sorted(census.items(), key=lambda kv: -kv[1]):
    print("ANCHOR_CENSUS %s %d" % (cls, count))
u.SystemLibrary.quit_editor()
