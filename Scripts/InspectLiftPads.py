"""Print what the bay lift's `LiftCarriage` actors actually are, before trimming any of them.

The lift is ten level actors that `BP_BayLift.UpdateServiceLift` moves only in Z. Four of them
(`lift_006`..`lift_009`, the ones `TestServiceLift.py` measures) carry the pads, and one of those
plates reaches about 34 cm inboard of the sill line into the fuel tank bay. Whether that plate can
be trimmed at all depends on things this prints: whether each pad is its own actor, where its mesh
sits relative to the actor transform (a baked offset makes a scale move the piece bodily), and which
local axis is the one to shorten.
"""
import unreal as u

level = u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
arms = [a for a in actors if 'LiftCarriage' in [str(t) for t in a.tags]]
print('PAD_COUNT %d' % len(arms))

for arm in sorted(arms, key=lambda a: a.get_actor_label()):
    comp = arm.static_mesh_component
    xf = comp.get_world_transform()
    loc = xf.translation
    rot = xf.rotation.rotator()
    scale = xf.scale3d
    mesh = comp.static_mesh
    mb = mesh.get_bounds().box_extent if mesh else u.Vector(0, 0, 0)
    mo = mesh.get_bounds().origin if mesh else u.Vector(0, 0, 0)
    ab, ae = arm.get_actor_bounds(False)
    print('PAD %s mesh=%s' % (arm.get_actor_label(),
                              mesh.get_path_name() if mesh else 'none'))
    print('PAD   transform loc=%.1f,%.1f,%.1f rot=%.1f,%.1f,%.1f scale=%.3f,%.3f,%.3f'
          % (loc.x, loc.y, loc.z, rot.pitch, rot.yaw, rot.roll,
             scale.x, scale.y, scale.z))
    print('PAD   mesh_bounds origin=%.1f,%.1f,%.1f extent=%.1f,%.1f,%.1f'
          % (mo.x, mo.y, mo.z, mb.x, mb.y, mb.z))
    print('PAD   world_bounds origin=%.1f,%.1f,%.1f extent=%.1f,%.1f,%.1f'
          % (ab.x, ab.y, ab.z, ae.x, ae.y, ae.z))
    print('PAD   parent=%s attached=%d visible=%s collision=%s'
          % (arm.get_attach_parent_actor(), len(arm.get_attached_actors()),
             comp.is_visible(), comp.get_collision_enabled()))

# The tank bay and the sill line, for the trim: car centre is (450, 460) with a 104 cm wide pan.
print('PAD_REF sill_left_x=398 sill_right_x=502 tank_x=409.5..445.5 tank_y=470..550')

# How wide the shells actually are, and where their lowest point sits at each pad centre: a pad that
# stops at the pan edge only reads as carrying the car if the body overhangs the pan there.
for sk_name in ('SK_SUV01_Rigged', 'SK_SUV02_Rigged'):
    sk = u.load_asset('/Game/Tire_Repair_Shop/Meshes/Vehicles/' + sk_name)
    if sk is None:
        print('PAD_SHELL %s missing' % sk_name)
        continue
    b = sk.get_bounds()
    print('PAD_SHELL %s origin=%.1f,%.1f,%.1f extent=%.1f,%.1f,%.1f width_if_y=%.1f width_if_x=%.1f'
          % (sk_name, b.origin.x, b.origin.y, b.origin.z,
             b.box_extent.x, b.box_extent.y, b.box_extent.z,
             2 * b.box_extent.y, 2 * b.box_extent.x))
# The shell's width in play: the least obvious number in the trim, because a pad that stops on the
# pan edge only carries the car if the body reaches the same line.
car = next((a for a in actors if a.get_actor_label() == 'InspectableCar'), None)
if car is not None:
    mesh = next((c for c in car.get_components_by_class(u.PoseableMeshComponent)
                 if c.get_name() == 'CarMesh'), None)
    if mesh is not None:
        xf = mesh.get_world_transform()
        sk = mesh.get_editor_property('skeletal_mesh')
        b = sk.get_bounds()
        print('PAD_CAR shell=%s scale=%.3f,%.3f,%.3f width=%.1f car_x=%.1f..%.1f'
              % (sk.get_name(), xf.scale3d.x, xf.scale3d.y, xf.scale3d.z,
                 2 * b.box_extent.y * xf.scale3d.y,
                 xf.translation.x - b.box_extent.y * xf.scale3d.y,
                 xf.translation.x + b.box_extent.y * xf.scale3d.y))
print('PAD_INSPECT_DONE')
