"""Is the fuel tank inside the body shell, and what covers it from the pit?

Casts vertical columns through the shell over the tank's footprint and reports every shell surface
in each column, in mesh space, next to the tank's own extent. Prints UB_ENCLOSE per variant.
"""
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from underbody_checks import (PREFIXES, VARIANTS, VEHICLES, _shape, mesh_from_asset, parts_under,
                              shell_hits)

car = u.load_asset("/Game/InspectionStation/Blueprints/BP_InspectableCar")
level = u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level("/Game/InspectionStation/Maps/Lvl_Garage")
actor = next(a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
             if a.get_actor_label() == "InspectableCar")
mesh = next(c for c in actor.get_components_by_class(u.PoseableMeshComponent)
            if c.get_name() == "CarMesh")
inv = mesh.get_world_transform().inverse_transform_location
tank = _shape(parts_under(actor)["FuelTank"])

# The tank in mesh space: centre, and the footprint columns to probe.
centre = inv(tank["centre"])
hx, hy = tank["half"][0], tank["half"][1]
corners = [inv(tank["centre"] + u.Vector(sx * tank["extent"].x * 0.8,
                                        sy * tank["extent"].y * 0.8, 0.0))
           for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1))]
bottom = tank["centre"].z - tank["extent"].z
above_z = tank["centre"].z + tank["extent"].z
u.log("UB_ENCLOSE tank_centre=(%.1f, %.1f, %.1f) extent=(%.1f, %.1f, %.1f)"
      % (centre.x, centre.y, centre.z, tank["extent"].x, tank["extent"].y, tank["extent"].z))
u.log("UB_ENCLOSE tank_footprint x=%.1f..%.1f y=%.1f..%.1f z=%.1f..%.1f"
      % (min(c.x for c in corners), max(c.x for c in corners),
         min(c.y for c in corners), max(c.y for c in corners), bottom, above_z))

spatial = u.GeometryScript_MeshSpatial
for idx, sk_name, _sm in VARIANTS:
    dyn, mode = mesh_from_asset(u.load_asset("%s/%s.%s" % (VEHICLES, sk_name, sk_name)))
    bvh = (dyn, spatial.build_bvh_for_mesh(dyn)[1])
    # The tank hangs across the car, so step across its footprint in both mesh axes.
    xs = [min(c.x for c in corners) + (max(c.x for c in corners) - min(c.x for c in corners)) * f
          for f in (0.1, 0.5, 0.9)]
    ys = [min(c.y for c in corners) + (max(c.y for c in corners) - min(c.y for c in corners)) * f
          for f in (0.1, 0.5, 0.9)]
    under, above, open_ = 0, 0, 0
    for x in xs:
        for y in ys:
            column = shell_hits(spatial, bvh, x, y)
            below = [z for z in column if z < bottom]
            over = [z for z in column if z > above_z]
            if below:
                under += 1
            elif over:
                above += 1
            else:
                open_ += 1
            u.log("UB_ENCLOSE v%d (%.0f, %.0f) shell=%s under=%d over=%d"
                  % (idx, x, y, [round(z, 1) for z in column], len(below), len(over)))
    u.log("UB_ENCLOSE v%d %s columns: skin_below_tank=%d floor_above_only=%d open=%d"
          % (idx, mode, under, above, open_))
u.log("UB_ENCLOSE_DONE")
u.SystemLibrary.quit_editor()
