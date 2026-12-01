"""Give both SUVs a real underside, taken from the City Sample vehicles this project already owns.

SUV01 (boxy, body on frame) gets the truck's ladder frame; SUV02 (crossover) gets a car's unibody with
twin exhausts. Each is cut out of its donor at full source detail and fitted by wheelbase, track and
axle height, so the axles meet the hubs. The SUVs' own floor is a flat slab with an empty space above it,
so a window is cut in a copy of each body for the real floor to show through.

Everything baked goes to /Game/CitySampleVehicles/InspectionUnderbody: that folder is git-ignored, and
pack content must not reach the public repository. Run this again after cloning or reinstalling the packs.

Idempotent. Prints RU_* markers; RU_PASS is the only success.
"""
import sys
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from underbody_checks import shell_hits
from underbody_hoses import RUBBER, STEEL, add_hoses

OUT = "/Game/CitySampleVehicles/InspectionUnderbody/"
CAR = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
GROUP, PART = "UnderbodyDetail", "RealUnderbody"
CITY = "/Game/CitySampleVehicles/"
KEEP = {"veh_undercar", "veh_engine", "veh_rim", "veh_tire"}  # the mechanical part of a donor
FIREWALL = 112.0  # ahead of this is engine bay, not cabin
FAR = 400.0

# Car space: +X forward, +Y right, Z up, wheels standing on z 0.
#   wheels / donor: front x, rear x, axle z. ceilings: (from x, to x, highest z) under the cabin floor.
#   window: boxes cut out of the body (x0, x1, z0, z1), |y| < 50 so the lift pads keep their sills at 53.
#   outer: where it is cut on out to the rockers (x0, x1), clear of the wheels and of the four lift pads.
SUVS = {
    "SUV01": dict(mesh=CITY + "vehicle04_Truck/Mesh/SM_vehTruck_vehicle04_No_Wheel",
                  wheels=(143.0, -132.1, 38.7), donor=(162.2, -180.8, 39.6), sy=0.82, sz=0.80,
                  x=(-190.0, 192.0), clearance=20.0, slab=36.8, depth=14.0, lined=True, arches=(-86.0, 92.0),
                  outer=((-84.0, -43.0), (-13.0, 13.0), (42.0, 86.0)), outer_z=48.0,
                  ceilings=((-FAR, 88.0, 55.5), (88.0, FIREWALL, 45.5), (FIREWALL, FAR, 90.0)),
                  window=((-186.0, -90.0, 12.0, 60.0), (-90.0, 88.0, 12.0, 48.0), (88.0, 188.0, 12.0, 44.0)),
                  # The truck's bed floor is above the cabin floor, and the firewall leaves a gap: close both. The
                  # last two are a floor pressing over the driver's left shin, and its mirror.
                  plates=((-186.0, 88.0, -50.0, 50.0, 55.8, 56.3), (88.0, FIREWALL, -50.0, 50.0, 45.2, 45.5),
                          (40.0, 64.0, -61.0, -43.0, 45.5, 55.8), (40.0, 64.0, 43.0, 61.0, 45.5, 55.8))),
    "SUV02": dict(mesh=CITY + "vehicle12_Car/Mesh/SM_vehCar_vehicle12_No_Wheel",
                  wheels=(154.7, -130.1, 36.0), donor=(152.0, -145.4, 33.6), sy=0.86, sz=0.86,
                  x=(-206.0, 206.0), clearance=15.0, slab=27.3, depth=8.0, lined=False, arches=(-84.0, 108.0),
                  outer=((-82.0, -43.0), (-13.0, 13.0), (42.0, 104.0)), outer_z=33.5,
                  ceilings=((-FAR, -50.0, 53.0), (-50.0, 88.0, 43.0), (88.0, FIREWALL, 48.5), (FIREWALL, FAR, 80.0)),
                  window=((-203.0, 203.0, 12.0, 33.5),),
                  # Jacking pads on the sills; the driver's left shin ends inside one.
                  plates=((50.0, 64.0, -58.0, -44.0, 25.0, 27.4), (50.0, 64.0, 44.0, 58.0, 25.0, 27.4))),
}
WINDOW_Y, OUTER_Y = 50.0, 74.0
WHEEL_Y = 61.0  # inboard face of the wheels: beside them the donor may reach no further out
PADS = ((-43.0, -13.0), (13.0, 42.0))  # where the lift presses; the slab stays and nothing hangs below it
SIDES = (-1, 1)

ASSETS, MESHES = u.EditorAssetLibrary, u.GeometryScript_AssetUtils
MOVE, MATS, CUT = u.GeometryScript_MeshTransforms, u.GeometryScript_Materials, u.GeometryScript_MeshBooleans
SPACE = u.GeometryScript_MeshSpatial


def box_mesh(x0, x1, y0, y1, z0, z1):
    mesh = u.DynamicMesh()
    u.GeometryScript_Primitives.append_box(
        mesh, u.GeometryScriptPrimitiveOptions(),
        u.Transform(location=u.Vector((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)),
        x1 - x0, y1 - y0, z1 - z0, 0, 0, 0, u.GeometryScriptPrimitiveOriginMode.CENTER)
    return mesh


def trim(mesh, *box):
    """Remove what is inside the box, leaving no cap: these meshes are open shells, not solids."""
    options = u.GeometryScriptMeshBooleanOptions()
    options.set_editor_property("fill_holes", False)
    options.set_editor_property("simplify_output", False)
    CUT.apply_mesh_boolean(mesh, u.Transform(), box_mesh(*box), u.Transform(),
                           u.GeometryScriptBooleanOperation.TRIM_INSIDE, options)


def trim_sides(mesh, x0, x1, y0, y1, z0, z1):
    for s in SIDES:
        trim(mesh, x0, x1, min(s * y0, s * y1), max(s * y0, s * y1), z0, z1)


def material(name, clean, dirty, roughness, metallic):
    """A plain surface broken up by grime, so that nothing down here is one flat colour."""
    path = "/Game/InspectionStation/Underbody/" + name
    if ASSETS.does_asset_exist(path):
        return u.load_asset(path)
    edit, asset = u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools().create_asset(
        name, "/Game/InspectionStation/Underbody", u.Material, u.MaterialFactoryNew())

    def node(cls, **props):
        made = edit.create_material_expression(asset, cls)
        for key, value in props.items():
            made.set_editor_property(key, value)
        return made

    where = node(u.MaterialExpressionLocalPosition)
    grime = node(u.MaterialExpressionNoise, scale=0.16, levels=4, output_min=0.0, output_max=1.0)
    edit.connect_material_expressions(where, "", grime, "Position")
    mix = node(u.MaterialExpressionLinearInterpolate)
    for key, colour in (("A", clean), ("B", dirty)):
        edit.connect_material_expressions(node(u.MaterialExpressionConstant3Vector,
                                               constant=u.LinearColor(*colour, 1.0)), "", mix, key)
    edit.connect_material_expressions(grime, "", mix, "Alpha")
    rough = node(u.MaterialExpressionLinearInterpolate, const_a=roughness - 0.1, const_b=min(roughness + 0.14, 1.0))
    edit.connect_material_expressions(grime, "", rough, "Alpha")
    edit.connect_material_property(mix, "", u.MaterialProperty.MP_BASE_COLOR)
    edit.connect_material_property(rough, "", u.MaterialProperty.MP_ROUGHNESS)
    edit.connect_material_property(node(u.MaterialExpressionConstant, r=metallic), "", u.MaterialProperty.MP_METALLIC)
    edit.recompile_material(asset)
    assert ASSETS.save_loaded_asset(asset, False)
    return asset


def bvh_of(mesh):
    return mesh, SPACE.build_bvh_for_mesh(mesh)[1]


def bake_body(name, suv):
    """A copy of the SUV with the flat slab opened. The pack's own mesh is never touched."""
    source = u.load_asset("/Game/Tire_Repair_Shop/Meshes/Vehicles/SK_%s_Rigged" % name)
    path = OUT + "SK_%s_Open" % name
    body = u.load_asset(path) if ASSETS.does_asset_exist(path) else \
        ASSETS.duplicate_asset(source.get_path_name().split(".")[0], path)
    mesh = u.DynamicMesh()
    read = u.GeometryScriptMeshReadLOD()
    read.lod_type = u.GeometryScriptLODType.SOURCE_MODEL
    MESHES.copy_mesh_from_skeletal_mesh(source, mesh, u.GeometryScriptCopyMeshFromAssetOptions(), read)
    for x0, x1, z0, z1 in suv["window"]:
        trim(mesh, x0, x1, -WINDOW_Y, WINDOW_Y, z0, z1)
    for x0, x1 in suv["outer"]:
        trim_sides(mesh, x0, x1, WINDOW_Y - 0.5, OUTER_Y, 12.0, suv["outer_z"])
    keep = u.GeometryScriptCopyMeshToAssetOptions()
    keep.enable_recompute_normals = keep.enable_recompute_tangents = keep.replace_materials = False
    _, outcome = MESHES.copy_mesh_to_skeletal_mesh(mesh, body, keep, u.GeometryScriptMeshWriteLOD())
    assert outcome == u.GeometryScriptOutcomePins.SUCCESS, name
    assert [m.material_slot_name for m in body.materials] == [m.material_slot_name for m in source.materials], \
        "paint and glass go by slot order"
    assert ASSETS.save_loaded_asset(body, False)
    return body, mesh


def bake_underside(name, suv):
    donor = u.load_asset(suv["mesh"])
    assert donor, "City Sample vehicles are not installed: %s" % suv["mesh"]
    read = u.GeometryScriptMeshReadLOD()
    read.lod_type = u.GeometryScriptLODType.SOURCE_MODEL  # the render LOD has a seventeenth of the triangles
    mesh = u.DynamicMesh()
    MESHES.copy_mesh_from_static_mesh(donor, mesh, u.GeometryScriptCopyMeshFromAssetOptions(), read)
    # Source material ids are not slot numbers; this list is in id order.
    materials, _, slots = MESHES.get_section_material_list_from_static_mesh(donor, read)[:3]
    for index, slot in enumerate(slots):
        if str(slot) not in KEEP:
            MATS.delete_triangles_by_material_id(mesh, index)
    (front, rear, axle), (dfront, drear, daxle) = suv["wheels"], suv["donor"]
    MOVE.translate_mesh(mesh, u.Vector(-dfront, 0, -daxle))
    MOVE.scale_mesh(mesh, u.Vector((front - rear) / (dfront - drear), suv["sy"], suv["sz"]), u.Vector(0, 0, 0))
    MOVE.translate_mesh(mesh, u.Vector(front, 0, axle))
    (x0, x1), y = suv["x"], OUTER_Y + 2.0
    open_cut = u.GeometryScriptMeshPlaneCutOptions()
    open_cut.set_editor_property("fill_holes", False)
    for at, turn in ((u.Vector(x1, 0, 0), u.Rotator(pitch=-90)), (u.Vector(x0, 0, 0), u.Rotator(pitch=90)),
                     (u.Vector(0, y, 0), u.Rotator(roll=90)), (u.Vector(0, -y, 0), u.Rotator(roll=-90))):
        CUT.apply_mesh_plane_cut(mesh, u.Transform(location=at, rotation=turn), open_cut)  # drops the +Z side
    for from_x, to_x, top in suv["ceilings"]:
        trim(mesh, from_x, to_x, -FAR, FAR, top, FAR)
    trim_sides(mesh, -FAR, suv["arches"][0], WHEEL_Y, FAR, -FAR, FAR)
    trim_sides(mesh, suv["arches"][1], FAR, WHEEL_Y, FAR, -FAR, FAR)
    for px0, px1 in PADS:
        trim_sides(mesh, px0, px1, WINDOW_Y, FAR, -FAR, suv["slab"] + 0.1)
    materials, slots = list(materials), [str(s) for s in slots]
    # The pinch weld: the seam that runs the length of a sill, between the wheels.
    welds = [(suv["arches"][0] + 6, suv["arches"][1] - 8, min(s * 81.6, s * 82.0), max(s * 81.6, s * 82.0),
              suv["slab"] - 2.0, suv["slab"] + 0.5) for s in SIDES]
    # The slab left over each lift pad gets the sides of a box section, so it is an outrigger and not a sheet.
    top, walls = suv["slab"] + suv["depth"], []
    for px0, px1 in PADS:
        walls += [(px0, px0 + 0.4, WINDOW_Y, OUTER_Y), (px1 - 0.4, px1, WINDOW_Y, OUTER_Y),
                  (px0, px1, WINDOW_Y - 0.4, WINDOW_Y)]
    if suv["lined"]:  # the body's painted inside would show past the donor's rocker
        walls += [(x0 - 1, x1 + 1, OUTER_Y, OUTER_Y + 0.4) for x0, x1 in suv["outer"]]
    walls = [(x0, x1, min(s * a, s * b), max(s * a, s * b), suv["slab"] + 0.1, top)
             for x0, x1, a, b in walls for s in SIDES]
    if suv["lined"]:
        walls += [(x0 - 1, x1 + 1, min(s * 56.0, s * OUTER_Y), max(s * 56.0, s * OUTER_Y), top - 0.4, top)
                  for x0, x1 in suv["outer"] for s in SIDES]
    for box in list(suv["plates"]) + welds + walls:
        plate = box_mesh(*box)
        MATS.enable_material_i_ds(plate)
        MATS.remap_material_i_ds(plate, 0, len(materials))
        u.GeometryScript_MeshEdits.append_mesh(mesh, plate, u.Transform())
    materials.append(material("M_Undercoat", (0.011, 0.011, 0.012), (0.024, 0.022, 0.020), 0.82, 0.0))
    slots.append("undercoat")
    add_hoses(name, mesh, {RUBBER: len(materials), STEEL: len(materials) + 1})
    materials += [material("M_Hose", (0.012, 0.012, 0.013), (0.030, 0.029, 0.028), 0.55, 0.0),
                  material("M_PipeSteel", (0.26, 0.25, 0.23), (0.12, 0.085, 0.06), 0.45, 0.85)]
    slots += [RUBBER, STEEL]
    path = OUT + "SM_Underbody_" + name
    asset = u.load_asset(path) if ASSETS.does_asset_exist(path) else None
    if asset:
        keep = u.GeometryScriptCopyMeshToAssetOptions()
        keep.enable_recompute_normals, keep.enable_recompute_tangents = False, True
        MESHES.copy_mesh_to_static_mesh(mesh, asset, keep, u.GeometryScriptMeshWriteLOD())
    else:
        fresh = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        fresh.enable_nanite, fresh.enable_recompute_tangents = True, True
        fresh.enable_recompute_normals = fresh.enable_collision = False
        asset, _ = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, path, fresh)
    assert asset, path
    asset.set_editor_property("static_materials", [
        u.StaticMaterial(material_interface=m, material_slot_name=s) for m, s in zip(materials, slots)])
    assert ASSETS.save_loaded_asset(asset, False)
    return asset, mesh


def check(name, suv, body, mesh):
    """The underside must clear the ground, stay out of the cabin, and leave the lift its sills."""
    low, high = (lambda b: (b.min, b.max))(u.GeometryScript_MeshQueries.get_mesh_bounding_box(mesh))
    assert low.z > suv["clearance"], (name, "hangs too low", low.z)
    under, shell = bvh_of(mesh), bvh_of(body)
    poked = []
    for x in range(int(suv["window"][0][0]) + 4, int(FIREWALL), 4):
        for y in range(-72, 73, 4):
            if abs(y) > 48 and not any(x0 <= x <= x1 for x0, x1 in suv["outer"]):
                continue  # under the slab there, not under the cabin
            # The cabin floor is the lowest body surface over the window.
            floor = [z for z in shell_hits(SPACE, shell, x, y) if z > 38.0]
            part = [z for z in shell_hits(SPACE, under, x, y) if z < 70.0]
            if floor and part and max(part) > min(floor) + 0.3:
                poked.append((x, y, round(max(part), 1), round(min(floor), 1)))
    assert not poked, (name, "pokes into the cabin", len(poked), poked[:8])
    for x in (17, 27, 37, -18, -28, -38):  # the width of the four lift pads
        for y in (-70, -53, 53, 70):
            sill = shell_hits(SPACE, shell, x, y)
            assert sill and abs(min(sill) - suv["slab"]) < 0.3, (name, "lift pad would miss the sill", x, y, sill)
            hung = shell_hits(SPACE, under, x, y)
            assert not hung or min(hung) >= suv["slab"], (name, "a part hangs into the lift pad", x, y, min(hung))
    print("RU_CHECK %s tris=%d lowest=%.1f highest=%.1f" % (name, mesh.get_triangle_count(), low.z, high.z))


def install():
    car = u.load_asset(CAR)
    sub, lib = u.get_engine_subsystem(u.SubobjectDataSubsystem), u.SubobjectDataBlueprintFunctionLibrary

    def parts():
        return {str(lib.get_variable_name(lib.get_data(h))): h
                for h in sub.k2_gather_subobject_data_for_blueprint(car)}

    def parent(handle):
        return str(lib.get_variable_name(lib.get_data(lib.get_parent_handle(lib.get_data(handle)))))

    handles = parts()
    if PART not in handles:
        handle, reason = sub.add_new_subobject(u.AddNewSubobjectParams(
            parent_handle=handles[GROUP], new_class=u.StaticMeshComponent, blueprint_context=car))
        assert lib.is_handle_valid(handle) and sub.rename_subobject(handle, PART), reason
        handles = parts()
    comp = lib.get_object(lib.get_data(handles[PART]))
    comp.set_static_mesh(u.load_asset(OUT + "SM_Underbody_SUV01"))
    comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)

    # The primitive chassis this replaces: everything else in the group.
    old = sorted(n for n, h in handles.items() if n != PART and parent(h) == GROUP)
    root = sub.k2_gather_subobject_data_for_blueprint(car)[0]
    for name in old:
        sub.delete_subobject(root, handles[name], car)
    left = sorted(n for n, h in parts().items() if n != PART and parent(h) == GROUP)
    assert not left, ("primitive parts survived", left)
    print("RU_RETIRED %d" % len(old))

    swapped = 0
    for node in B.find_nodes(B.get_graph(car, "ResetCar"), ""):
        info = B._get_node_info(node)
        if info.type_id.endswith("SetSkinnedAssetAndUpdate"):
            for pin in info.input_pins:
                for name in SUVS:
                    if pin.name == "NewMesh" and ("SK_%s_" % name) in str(pin.value):
                        B.set_pin_value(pin.pin_id, "%sSK_%s_Open.SK_%s_Open" % (OUT, name, name))
                        swapped += 1
    assert swapped == len(SUVS), ("body swap nodes", swapped)

    # FitExhaustCase runs once per customer, after the variant is chosen: the place to fit the underside.
    graph = B.get_graph(car, "FitExhaustCase")
    source = B.read_graph_dsl(graph)
    if PART not in source:
        fit = "".join(
            '(if (== (Variables|Default|GetVariantIdx) %d) (Components|StaticMesh|SetStaticMesh :self '
            '(Variables|Default|Get%s) :NewMesh "%sSM_Underbody_%s.SM_Underbody_%s"))'
            % (i, PART, OUT, n, n) for i, n in ((1, "SUV01"), (2, "SUV02")))
        # The driver's feet are below the cabin floor in both cars, so hiding them only shows from the pit.
        # Last in the function: a failed cast ends the branch, and must not take the case with it.
        feet = ('(bind driver (Utilities|Casting|CastToSkeletalMeshComponent (Actor|GetComponentByClass)))'
                + "".join('(Components|SkinnedMesh|HideBonebyName :self driver :BoneName "%s")' % bone
                          for bone in ("LeftFoot", "RightFoot")))
        start, end = "(if (not (Variables|Default|GetUnderbodyFitted))", "(Variables|Default|SetUnderbodyFitted true)"
        assert source.count(start) == 1 and source.count(end) == 1
        B.write_graph_dsl(graph, source.replace(start, start + " " + fit).replace(end, end + " " + feet))
    for node in B.find_nodes(graph, ""):
        for pin in B._get_node_info(node).input_pins:
            if pin.name == "ComponentClass":  # the text form drops it, leaving a lookup that finds no driver
                B.set_pin_value(pin.pin_id, "/Script/Engine.SkeletalMeshComponent")
    fitted = B.read_graph_dsl(graph)
    assert fitted.count("SetStaticMesh") == 2 and fitted.count("HideBone") == 2, fitted
    assert fitted.count('GetComponentByClass "/Script/Engine.SkeletalMeshComponent"') == 1, fitted
    assert fitted.index("SetUnderbodyFitted true") < fitted.index("CastToSkeletalMeshComponent"), fitted
    B.compile_blueprint(car, True)
    status = str(car.get_editor_property("status")).upper()
    assert "ERROR" not in status, status
    assert ASSETS.save_loaded_asset(car, False)


for suv_name, suv_spec in SUVS.items():
    opened, opened_mesh = bake_body(suv_name, suv_spec)
    underside, underside_mesh = bake_underside(suv_name, suv_spec)
    check(suv_name, suv_spec, opened_mesh, underside_mesh)
install()
print("RU_PASS")
