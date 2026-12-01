"""Replace the flat car underside with a chassis built to real component proportions.

Everything is parented to a single `UnderbodyDetail` scene component under `CarMesh`, in car space:
+X forward, +Y across, Z up. Idempotent: re-running re-applies transforms, it never duplicates.

Sizes follow production-car practice, with the vertical ones compressed because this shell's floor
sits only ~26 cm over the underbody (a real car has ~45 cm), so tall parts (springs, discs) are
shortened to the space while keeping their real diameter:
  - ladder frame rails 160 x 70 mm C-section (truck practice is 150-300 x 90 mm),
  - 65 mm exhaust (Land Rover Discovery 3 front section is 60 mm, rear 70 mm),
  - centre muffler ~25 L (Discovery 3 centre silencer is 25.2 L),
  - 55 L fuel tank (Audi Q3 55 L, SQ5 65 L in the same class),
  - 130 mm coil springs, 70 mm shock bodies, 80 mm propshaft, 90 mm axle tube,
  - 350 mm rear brake discs on 4.7 m SUVs (Audi SQ5), reduced to fit the model's axle height,
  - 4.75 mm brake pipe, 8 mm fuel line, 0.9 mm heat shields (GM chassis practice).
"""
import sys
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from underbody_checks import GARAGE, PREFIXES, verify

CAR = "/Game/InspectionStation/Blueprints/BP_InspectableCar"
GROUP = "UnderbodyDetail"

car = u.load_asset(CAR)
sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
lib = u.SubobjectDataBlueprintFunctionLibrary
handles = {str(lib.get_variable_name(lib.get_data(h))): h
           for h in sub.k2_gather_subobject_data_for_blueprint(car)}


def ensure(name, parent, cls, loc=(0, 0, 0)):
    if name not in handles:
        handle, reason = sub.add_new_subobject(
            u.AddNewSubobjectParams(parent_handle=handles[parent], new_class=cls, blueprint_context=car))
        assert lib.is_handle_valid(handle) and sub.rename_subobject(handle, name), (name, reason)
        handles[name] = handle
    obj = lib.get_object(lib.get_data(handles[name]))
    obj.modify()
    obj.set_editor_property("relative_location", u.Vector(*loc))
    return obj


steel = u.load_asset("/Game/InspectionStation/Compartment/M_BrushedFastener")
rubber = u.load_asset("/Game/InspectionStation/Compartment/M_CargoLiner")
CUBE = u.load_asset("/Engine/BasicShapes/Cube")
CYL = u.load_asset("/Engine/BasicShapes/Cylinder")

# CarMesh already carries the car's -90 yaw (the car's length runs along world Y), so the parts are
# authored directly in mesh space: +X forward, +Y across, Z up. Any extra yaw here skews them.
group = ensure(GROUP, "CarMesh", u.SceneComponent, (0, 0, 0))
group.set_editor_property("relative_rotation", u.Rotator(yaw=0.0))


WANTED = {GROUP}


def part(name, loc, size, mat=steel, shape="Cube", pitch=0.0, roll=0.0, yaw=0.0, parent=GROUP):
    """size is the finished size in cm (the prototyping shapes are 100 cm across)."""
    WANTED.add(name)
    obj = ensure(name, parent, u.StaticMeshComponent, loc)
    obj.set_static_mesh(CUBE if shape == "Cube" else CYL)
    obj.set_editor_property("relative_scale3d", u.Vector(*(v / 100 for v in size)))
    # Rotator's positional order is (roll, pitch, yaw); name them so pitch 90 really is pitch.
    obj.set_editor_property("relative_rotation", u.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    obj.set_material(0, mat)
    obj.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return obj


# --- ladder frame ------------------------------------------------------------------------------
# Two 160 x 70 mm C-section rails 90 cm apart, as under a body-on-frame utility, with a top flange
# and five tubular cross members; the member positions leave the tank bay clear.
for side, y in (("L", -45.0), ("R", 45.0)):
    # The left rail's lower web is cut away over the fuel tank bay (x -95..-15); the continuous top
    # flange carries the rail there, and the opening is what lets a pit view see the tank's side.
    spans = ((0.0, 300.0),) if side == "R" else ((67.5, 165.0), (-122.5, 55.0))
    for index, (x, length) in enumerate(spans):
        name = ("FrameRail" + side if len(spans) == 1
                else "FrameRail%s%s" % (side, "Front" if index == 0 else "Rear"))
        part(name, (x, y, 14), (length, 7, 16))
    part("RailFlange" + side, (0, y, 23), (300, 11, 2))
for index, x in enumerate((-165.0, -100.0, 5.0, 80.0, 145.0)):
    part(f"CrossMember{index}", (x, 0, 12), (8, 8, 96), shape="Cylinder", roll=90)
    if 0 < index < 4:  # the end members are plain: the rear one backs the axle, the front braces the subframe
        part(f"CrossGussetA{index}", (x - 8, -49, 9), (10, 4, 6))
        part(f"CrossGussetB{index}", (x + 8, 49, 9), (10, 4, 6))

# --- floor pan, stamped ribs, tunnel, seat pans ------------------------------------------------
part("FloorPan", (0, 0, 23.5), (240, 104, 3))
for index, y in enumerate((-48.0, -28.0, -8.0, 12.0, 32.0, 48.0)):
    part(f"FloorRib{index}", (0, y, 22), (244, 4, 3))
part("TransmissionTunnel", (30, 0, 20), (190, 26, 10))
part("SeatTubFront", (10, 0, 17), (70, 96, 8))
# The rear seat pan is the tank cover: it sits on top of the floor, with the tank beneath it.
part("SeatTubRear", (-70, 0, 23), (65, 96, 4))

# --- fuel tank ---------------------------------------------------------------------------------
# 55 L class tank in the bay between the rear seat pan and the propshaft, outboard of the shaft and
# inboard of the left rail: 80 x 36 x 17 cm is 49 L usable. Straps wrap over it, skid plate below,
# filler neck and carbon canister at its ends.
part("FuelTank", (-50, -22.5, 9.5), (80, 36, 17))  # 1 cm lower: belly at z 1, below the notched rail
part("FuelTankSkid", (-50, -22.5, 0.5), (84, 40, 1), rubber)
for index, x in enumerate((-70.0, -30.0)):
    part(f"TankStrap{index}", (x, -22.5, 9.5), (4, 40, 18), rubber)
part("FillerNeck", (-88, -34, 19), (8, 8, 8), steel, "Cylinder")
part("CharcoalCanister", (5, -34, 6), (16, 10, 8), rubber)

# --- driveline ---------------------------------------------------------------------------------
part("DriveShaft", (25, 0, 16), (8, 8, 190), steel, "Cylinder", pitch=90)
part("DriveShaftYokeFront", (118, 0, 16), (10, 10, 6), steel, "Cylinder", pitch=90)
part("DriveShaftYokeRear", (-68, 0, 16), (10, 10, 6), steel, "Cylinder", pitch=90)
part("CentreBearing", (55, 0, 16), (12, 8, 8), rubber)
part("DiffHousing", (-138, 0, 13), (30, 26, 18), rubber)
part("DiffCover", (-154, 0, 13), (14, 14, 3), steel, "Cylinder", pitch=90)
part("RearAxleTube", (-150, 0, 12), (9, 9, 104), steel, "Cylinder", roll=90)
for side, y in (("L", -1), ("R", 1)):
    part("HalfShaft" + side, (-150, y * 44, 12), (8, 8, 20), steel, "Cylinder", roll=90)
    part("RearBrakeDisc" + side, (-150, y * 56, 12), (20, 20, 2.5), steel, "Cylinder", roll=90)
    part("BrakeCaliper" + side, (-160, y * 56, 12), (10, 8, 14), rubber)

# --- rear suspension ---------------------------------------------------------------------------
for side, y in (("L", -1), ("R", 1)):
    part("TrailingArm" + side, (-126, y * 38, 10), (60, 8, 8), steel, yaw=y * 10)
    part("CoilSpring" + side, (-140, y * 38, 14), (13, 13, 16), steel, "Cylinder")
    part("ShockAbsorber" + side, (-128, y * 34, 12), (7, 7, 20), rubber, "Cylinder", pitch=y * 20)
    part("SwayBarLink" + side, (-120, y * 44, 10), (3, 3, 10), steel, "Cylinder")
part("PanhardRod", (-160, 0, 6), (4, 4, 96), steel, "Cylinder", roll=90)
part("SwayBarRear", (-120, 0, 6), (4, 4, 100), steel, "Cylinder", roll=90)
part("SpringSeatL", (-140, -38, 5), (15, 15, 3), rubber)
part("SpringSeatR", (-140, 38, 5), (15, 15, 3), rubber)

# --- front suspension and steering -------------------------------------------------------------
part("FrontSubframe", (130, 0, 16), (18, 116, 12))
for side, y in (("L", -1), ("R", 1)):
    part("LowerArmFront" + side, (122, y * 44, 12), (62, 8, 8), steel, yaw=y * 8)
    part("LowerArmRear" + side, (108, y * 46, 12), (56, 8, 8), steel, yaw=-y * 12)
    part("Strut" + side, (138, y * 42, 13), (8, 8, 22), steel, "Cylinder")
    part("TieRod" + side, (145, y * 40, 20), (3, 3, 26), steel, "Cylinder", roll=90)
part("SteeringRack", (132, 0, 20), (7, 7, 92), steel, "Cylinder", roll=90)
part("SwayBarFront", (152, 0, 10), (4, 4, 104), steel, "Cylinder", roll=90)

# --- exhaust -----------------------------------------------------------------------------------
# 65 mm system down the right side, clear of the propshaft, with a 36 cm catalyst and a ~25 L
# centre muffler, plus the heat shields the OEM fit above the hot sections.
part("ExhaustPipeFront", (20, 24, 12), (6.5, 6.5, 130), steel, "Cylinder", pitch=90)
part("CatalyticConverter", (55, 24, 13), (36, 16, 12))
part("Muffler", (-35, 26, 12), (52, 26, 15))
part("Resonator", (-95, 26, 12), (26, 12, 10))
part("ExhaustTailpipe", (-145, 28, 19), (5.5, 5.5, 55), steel, "Cylinder", pitch=90)
part("HeatShieldExhaust", (-35, 26, 20.4), (58, 30, 1.5))
for index, (x, y, z) in enumerate(((10, 26, 18), (-60, 26, 18), (-120, 26, 20))):
    part(f"ExhaustHanger{index}", (x, y, z), (4, 4, 6), rubber)

# --- pipework ----------------------------------------------------------------------------------
for side, y in (("L", -58.0), ("R", 58.0)):
    part("BrakeLine" + side, (0, y, 20), (0.5, 0.5, 210), rubber, "Cylinder", pitch=90)
    part("FuelLine" + side, (0, y * 0.52, 21), (0.8, 0.8, 210), rubber, "Cylinder", pitch=90)

# --- jacking and hardware ----------------------------------------------------------------------
for index, (x, y) in enumerate(((-125, -58), (-125, 58), (125, -58), (125, 58))):
    part(f"JackPoint{index}", (x, y, 8), (14, 10, 5), rubber)
    part(f"JackPad{index}", (x, y, 5), (8, 6, 3), steel)
for index, (x, y) in enumerate(((-135, -48), (130, -48), (-135, 48), (130, 48))):
    part(f"UnderbodyBolt{index}", (x, y, 22), (4, 4, 3), steel, "Cylinder")

# Parts from earlier layouts are left behind by `ensure`, and are deleted here. ExhaustRepair is the
# exception: four graph nodes still read it (see EXHAUST-REPAIR-REMOVAL.md), and it is the parent of
# the twelve exhaust-repair props, so its removal is a separate one-shot job:
# Scripts/RemoveExhaustRepairAnchor.py. Nothing else in this list has children.
RETAINED = ("ExhaustRepair",)
legacy = [name for name in handles if name not in WANTED and str(name).startswith(PREFIXES)]
doomed = sorted(set(legacy) - set(RETAINED))
ctx = sub.k2_gather_subobject_data_for_blueprint(car)[0]
deleted = []
for name in doomed:
    try:
        if sub.delete_subobject(ctx, handles[name], car):
            deleted.append(name)
    except Exception as err:
        print("CAR_UNDERBODY_DELETE_FAIL %s %s" % (name, repr(err)[:120]))
if deleted:
    print("CAR_UNDERBODY_RETIRED deleted=%d %s" % (len(deleted), " ".join(sorted(deleted))))
# delete_subobject can report success while the node stays behind, so look for the names again.
still_there = {str(lib.get_variable_name(lib.get_data(h)))
               for h in sub.k2_gather_subobject_data_for_blueprint(car)}
assert not (set(doomed) & still_there), "retired parts survived the delete: %s" % sorted(set(doomed) & still_there)

B.compile_blueprint(car, True)
status = str(car.get_editor_property("status")).upper()
assert "ERROR" not in status, status
assert u.EditorAssetLibrary.save_loaded_asset(car, False)
print("CAR_UNDERBODY_BUILT components=%d" % len(handles))

# A rebuild is only finished once both underbody checks agree: shell clipping against both
# variants and the part-to-part overlap audit against the baseline. Either one alone can miss a
# part move that the other catches.
# The placed car was loaded before this rebuild and still holds the old parts; measure a fresh one.
u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(GARAGE)
assert verify(), "underbody checks failed after rebuild"
print("CAR_UNDERBODY_VERIFIED components=%d" % len(handles))
