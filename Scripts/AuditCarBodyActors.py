"""Log every level actor that draws an SUV02 body part, with component bounds."""

import unreal


def log(message):
    unreal.log("CAR_BODY_AUDIT " + message)


actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
log(f"BEGIN actors={len(actors)}")
found = 0
for actor in actors:
    parts = []
    for component in actor.get_components_by_class(unreal.StaticMeshComponent):
        try:
            mesh = component.get_editor_property("static_mesh")
        except Exception:
            mesh = None
        if mesh and "SUV02" in mesh.get_name():
            loc = component.get_relative_transform().translation
            parts.append((component.get_name(), mesh.get_name(), loc, component))
    for component in actor.get_components_by_class(unreal.SkeletalMeshComponent):
        try:
            mesh = component.get_editor_property("skeletal_mesh_asset")
        except Exception:
            mesh = None
        if mesh and "SUV" in mesh.get_name():
            loc = component.get_relative_transform().translation
            parts.append((component.get_name(), "SK:" + mesh.get_name(), loc, component))
    if not parts:
        continue
    found += 1
    origin, extent = actor.get_actor_bounds(False)
    log(
        f"ACTOR label={actor.get_actor_label()!r} class={actor.get_class().get_name()!r} "
        f"loc=({actor.get_actor_location().x:.1f},{actor.get_actor_location().y:.1f},{actor.get_actor_location().z:.1f}) "
        f"bounds_origin=({origin.x:.1f},{origin.y:.1f},{origin.z:.1f}) bounds_extent=({extent.x:.1f},{extent.y:.1f},{extent.z:.1f})"
    )
    for name, mesh_name, loc, component in parts:
        try:
            b = component.get_editor_property("bounds")
            bs = f" comp_bounds=({b.origin.x:.1f},{b.origin.y:.1f},{b.origin.z:.1f}) comp_ext=({b.box_extent.x:.1f},{b.box_extent.y:.1f},{b.box_extent.z:.1f})"
        except Exception:
            bs = ""
        log(
            f"  PART actor={actor.get_actor_label()!r} name={name!r} mesh={mesh_name!r} "
            f"rel=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}){bs}"
        )
log(f"END actors_with_suv={found}")
unreal.SystemLibrary.quit_editor()
