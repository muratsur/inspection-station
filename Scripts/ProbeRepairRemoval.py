"""Facts needed to remove ExhaustRepair: the children's transforms, and how WBP_HUD names it.

Prints the anchor's own relative transform, every child's relative transform (so a re-parent can keep
them where they are), and every node in WBP_HUD that mentions ExhaustRepair by variable, member,
pin default object or string literal.
"""
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))

CAR = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
HUD = "/Game/InspectionStation/UI/WBP_HUD"
TARGET = "ExhaustRepair"

sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
lib = u.SubobjectDataBlueprintFunctionLibrary
bp = u.load_asset(CAR)
handles = {str(lib.get_variable_name(lib.get_data(h))): h
           for h in sub.k2_gather_subobject_data_for_blueprint(bp)}

anchor = lib.get_object(lib.get_data(handles[TARGET]))
print("ANCHOR_XFORM self loc=%s rot=%s scale=%s" % (anchor.get_editor_property("relative_location"),
                                                    anchor.get_editor_property("relative_rotation"),
                                                    anchor.get_editor_property("relative_scale3d")))
parent_name = str(lib.get_variable_name(lib.get_data(lib.get_parent_handle(lib.get_data(handles[TARGET])))))
print("ANCHOR_XFORM parent=%s" % parent_name)
for name in sorted(handles):
    data = lib.get_data(handles[name])
    up = str(lib.get_variable_name(lib.get_data(lib.get_parent_handle(data))))
    if up != TARGET:
        continue
    obj = lib.get_object(data)
    print("ANCHOR_CHILD %s class=%s loc=%s rot=%s scale=%s" % (
        name, obj.get_class().get_name(),
        obj.get_editor_property("relative_location") if hasattr(obj, "get_editor_property") else "?",
        obj.get_editor_property("relative_rotation"),
        obj.get_editor_property("relative_scale3d")))

# How does the HUD name it?
hud = u.load_asset(HUD)
print("ANCHOR_HUD graphs=%s" % u.BlueprintEditorLibrary.list_graph_names(hud))
for graph in u.BlueprintEditorLibrary.list_graphs(hud):
    try:
        gname = graph.get_name()
        nodes = graph.get_editor_property("nodes") or []
    except Exception:
        continue
    for node in nodes:
        try:
            nclass = node.get_class().get_name()
            nname = node.get_name()
        except Exception:
            continue
        hits = []
        for prop in ("variable_reference", "member_reference", "function_reference"):
            try:
                ref = node.get_editor_property(prop)
            except Exception:
                continue
            for field in ("member_name", "member_parent"):
                value = str(getattr(ref, field, "") or "")
                if TARGET in value:
                    hits.append("%s.%s=%s" % (prop, field, value))
        try:
            pins = node.get_editor_property("pins") or []
        except Exception:
            pins = []
        for pin in pins:
            try:
                default = pin.get_editor_property("default_object")
            except Exception:
                default = None
            if default is not None and TARGET in default.get_name():
                hits.append("pin_default=%s" % default.get_name())
            try:
                text = str(pin.get_editor_property("default_value"))
            except Exception:
                text = ""
            if TARGET in text:
                hits.append("pin_text=%s" % text[:60])
        if hits:
            print("ANCHOR_HUD_REF graph=%s node=%s class=%s %s" % (gname, nname, nclass, hits))
u.SystemLibrary.quit_editor()
