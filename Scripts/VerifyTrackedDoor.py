"""Check the placed Blueprint leaves, including the bottom and top of each hinge."""
import unreal as U, math
def verify_track_doors():
 api=U.get_editor_subsystem(U.EditorActorSubsystem)
 actors=api.get_all_level_actors()
 def dist(a,b): return (a-b).length()
 for role in ('EntryDoor','ExitDoor'):
  ctrl=next(a for a in actors if U.Name(role) in a.tags)
  base=ctrl.get_actor_location();assert abs(base.z-5.66)<.01
  fixed=next(a for a in actors if a.get_actor_label()=='FixedTrack_'+role)
  orig=fixed.get_actor_location()
  leaves=sorted((a for a in actors if a.get_actor_label().startswith(role+'_HingedLeaf_')),key=lambda a:a.get_actor_label())
  assert len(leaves)==4
  try:
   for phase in (0,.25,.5,.75,1,.5,0):
    ctrl.set_actor_location(base+U.Vector(0,0,324.34*phase),False,False)
    ends=[]
    for a in leaves:
     a.call_method('ReceiveTick',(1/60,))
     assert a.get_attach_parent_actor()==ctrl
     c=a.static_mesh_component
     assert c.static_mesh and c.get_collision_enabled()!=U.CollisionEnabled.NO_COLLISION
     start=a.get_actor_location();end=start+a.get_actor_up_vector()*72.425
     if ends: assert dist(ends[-1],start)<.25,(role,phase,ends[-1],start)
     ends.append(end)
    bottom=leaves[0].get_actor_location()-base;tip=ends[-1]-base
    assert abs(bottom.z-min(250*phase,219+65*math.sin(max(0,250*phase-219)/65)))<.1 if phase*250>219 else abs(bottom.z-250*phase)<.1
    assert -289<=tip.y<=.1 and tip.z<291 and dist(fixed.get_actor_location(),orig)<.001
    print('TRACK_POSE_VERIFIED',role,phase,bottom,tip)
  finally:
   ctrl.set_actor_location(base,False,False)
   for a in leaves:a.call_method('ReceiveTick',(1/60,))
verify_track_doors()
