import unreal
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
for a in actors:
    p = a.get_actor_location()
    if 700 < p.y < 1150 and -300 < p.x < 800 and not a.get_actor_label().startswith('SectionalDoorSlat_'):
        comp = getattr(a, 'static_mesh_component', None)
        if comp and comp.static_mesh:
            unreal.log('NEAR_DOOR '+str((a.get_actor_label(), str(p), comp.static_mesh.get_path_name(), str(a.tags), str(a.get_actor_scale3d()),str(a.get_actor_bounds(False)))))
