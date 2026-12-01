"""Bridge the recessed service channel beneath the two tire paths."""
import unreal as u
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
api=u.get_editor_subsystem(u.EditorActorSubsystem)
actors=api.get_all_level_actors()
mesh=u.load_asset('/Engine/BasicShapes/Cube')
material=u.load_asset('/Game/InspectionStation/Compartment/M_CargoLiner')
assert mesh and material
for suffix,x in [('Left',374),('Right',526)]:
    label='ServiceBayWheelStrip'+suffix
    location=u.Vector(x,460,-2)
    actor=next((a for a in actors if a.get_actor_label()==label),None)
    if not actor:
        actor=api.spawn_actor_from_class(u.StaticMeshActor,location)
        actor.set_actor_label(label)
    actor.modify()
    comp=actor.static_mesh_component
    comp.modify()
    comp.set_static_mesh(mesh)
    comp.set_material(0,material)
    actor.set_actor_location(location,False,True)
    actor.set_actor_scale3d(u.Vector(.48,5.5,.04))
    comp.set_collision_profile_name('BlockAll')
    origin,extent=actor.get_actor_bounds(False)
    assert abs(origin.z+extent.z)<.01
assert level.save_current_level()
print('SERVICE_WHEEL_STRIPS_SAVED')
