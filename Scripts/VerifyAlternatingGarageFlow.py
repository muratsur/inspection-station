"""Validate the two-door customer lifecycle without running PIE."""

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools


ASSET = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
LEVEL = "/Game/InspectionStation/Maps/Lvl_Garage"


def graph_named(blueprint, name):
    return next(
        graph
        for graph in unreal.BlueprintEditorLibrary.list_graphs(blueprint)
        if graph.get_name() == name
    )


def node_named(graph, name):
    return next(
        node for node in BlueprintTools.find_nodes(graph) if node.get_name() == name
    )


def pin_named(node, direction, name):
    info = BlueprintTools._get_node_info(node)
    pins = info.output_pins if direction == "out" else info.input_pins
    return next(pin for pin in pins if pin.name == name)


blueprint = unreal.load_asset(ASSET)
report = graph_named(blueprint, "Report")
event_graph = graph_named(blueprint, "EventGraph")
reset_graph = graph_named(blueprint, "ResetCar")

clearance_reset = node_named(event_graph, "K2Node_CallFunction_5843")
clearance_execute = pin_named(clearance_reset, "in", "execute")
if not clearance_execute.connected_pins:
    raise RuntimeError("Authored Phase 2 ResetCar call is disconnected")

lane_values = {
    BlueprintTools.get_pin_value(
        pin_named(node_named(reset_graph, node_name), "in", "Value").pin_id
    )
    for node_name in ("K2Node_CallFunction_86", "K2Node_CallFunction_87")
}
if lane_values != {"150.0", "450.0"}:
    raise RuntimeError(f"Garage lanes do not alternate: {sorted(lane_values)}")

expected_inputs = (
    (event_graph, "K2Node_CallFunction_5852", "Value", "330.0"),
    (event_graph, "K2Node_CallFunction_5865", "Value", "330.0"),
    (event_graph, "K2Node_CallFunction_5806", "Value", "0.0"),
    (event_graph, "K2Node_CallFunction_5841", "Value", "0"),
    (reset_graph, "K2Node_CallFunction_89", "Y", "2200.0"),
)
for graph, node_name, pin_name, expected in expected_inputs:
    actual = BlueprintTools.get_pin_value(
        pin_named(node_named(graph, node_name), "in", pin_name).pin_id
    )
    if actual != expected:
        raise RuntimeError(
            f"Unexpected lifecycle value {node_name}.{pin_name}: {actual} != {expected}"
        )

phase_selector = node_named(event_graph, "K2Node_Select_544")
arrival_proximity = pin_named(phase_selector, "in", "Option 0")
departure_proximity = pin_named(phase_selector, "in", "Option 1")
if not arrival_proximity.connected_pins:
    raise RuntimeError("Arrival player-proximity avoidance was disconnected")
if departure_proximity.connected_pins:
    raise RuntimeError("Departure is still blocked by player proximity")
if BlueprintTools.get_pin_value(departure_proximity.pin_id) != "false":
    raise RuntimeError("Departure proximity default is not false")

unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
doors = {}
generated = []
for actor in actors:
    tags = {str(tag) for tag in actor.tags}
    if actor.get_actor_label().startswith(("SectionalDoorSlat_", "GarageDoorFixedFrame_")):
        generated.append(actor.get_actor_label())
    for role in ("EntryDoor", "ExitDoor"):
        if role in tags:
            component = actor.static_mesh_component
            material = component.get_material(0)
            doors[role] = {
                "x": round(actor.get_actor_location().x),
                "mesh": component.static_mesh,
                "material": material.get_path_name() if material else "",
            }

door_positions = {role: values["x"] for role, values in doors.items()}
if door_positions != {"EntryDoor": 450, "ExitDoor": 150}:
    raise RuntimeError(f"Garage door roles are not aligned to both lanes: {doors}")
if generated:
    raise RuntimeError(f"Broken generated door visuals remain: {generated}")
for role, values in doors.items():
    if values["mesh"] is None or "CollisionOnly" in values["material"]:
        raise RuntimeError(f"{role} is not using a visible door mesh/material: {values}")

unreal.log(
    "ALTERNATING_GARAGE_FLOW_VERIFIED "
    f"lanes={sorted(lane_values)} doors={door_positions} generated=0 "
    "phase2_proximity=false door_open_z=330 spawn_y=2200 "
    "handoff=Phase2Waypoint0 door_gate=disabled reset=connected"
)