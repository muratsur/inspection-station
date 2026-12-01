"""Does WBP_HUD still compile, and does it still mention ExhaustRepair?

The HUD asset named ExhaustRepair in its package, but no node in its graphs references the component,
so this compiles the widget and re-scans for the name. Prints HUD_CHECK lines.
"""
import unreal as u

HUD = "/Game/InspectionStation/UI/WBP_HUD"
TARGET = "ExhaustRepair"

hud = u.load_asset(HUD)
status = u.BlueprintEditorLibrary.compile_blueprint(hud)
print("HUD_CHECK compile=%s" % str(status).split(".")[-1])

mentions = 0
for graph in u.BlueprintEditorLibrary.list_graphs(hud):
    try:
        nodes = graph.get_editor_property("nodes") or []
    except Exception:
        continue
    for node in nodes:
        blob = ""
        for prop in ("variable_reference", "member_reference", "function_reference"):
            try:
                blob += str(node.get_editor_property(prop))
            except Exception:
                pass
        try:
            for pin in node.get_editor_property("pins") or []:
                blob += str(pin.get_editor_property("default_value"))
                default = pin.get_editor_property("default_object")
                blob += default.get_name() if default is not None else ""
        except Exception:
            pass
        if TARGET in blob:
            mentions += 1
            print("HUD_CHECK node=%s class=%s" % (node.get_name(), node.get_class().get_name()))
print("HUD_CHECK mentions=%d" % mentions)
u.SystemLibrary.quit_editor()
