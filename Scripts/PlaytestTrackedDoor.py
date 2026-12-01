"""Run in a separate editor with -ExecutePythonScript. Never saves the level."""
import unreal as u,time
from pathlib import Path
P=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/'TrackDoorBuild'
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
ed.set_level_viewport_camera_info(u.Vector(102,410,152),u.Rotator(0,9,56))
cap_pos=u.Vector(318,618,105)
cap_rot=u.MathLibrary.find_look_at_rotation(cap_pos,u.Vector(450,840,170))
camera=u.get_editor_subsystem(u.EditorActorSubsystem).spawn_actor_from_class(u.SceneCapture2D,cap_pos,cap_rot)
camera.tags=[u.Name('TrackTestCamera')]
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic(); step=0; last=start
def finish():
 u.unregister_slate_post_tick_callback(cb)
 level.editor_request_end_play()
 u.EditorPythonScripting.set_keep_python_script_alive(False)
def update(delta):
 global step,last
 try:
  now=time.monotonic()
  if now-start>160:raise RuntimeError('PIE verification timed out')
  w=ed.get_game_world()
  if not w or now-last<2:return
  actors=u.GameplayStatics.get_all_actors_with_tag(w,u.Name('EntryDoor'))
  if not actors:return
  u.GameplayStatics.set_game_paused(w,False)
  c=actors[0]; leaves=sorted([x for x in c.get_attached_actors() if 'BP_HingedSection' in x.get_class().get_name()],key=lambda x:x.get_class().get_name())
  assert len(leaves)==4
  phase=[0,.50,1,.50,0][step//2]
  if step%2==0:
   # Isolate the actuator from AI commands for the duration of this throwaway simulation.
   for a in u.GameplayStatics.get_all_actors_of_class(w,u.Actor):
    if a.get_class().get_name().startswith('BP_InspectableCar'):a.set_actor_tick_enabled(False)
   p=c.get_actor_location();p.z=5.66+324.34*phase;c.set_actor_location(p,False,False)
  else:
   bottom=leaves[0].get_actor_location()
   expect={0:5.66,.5:130.66,1:254.498}[phase]
   assert abs(bottom.z-expect)<.2,(phase,bottom,c.get_actor_location(),leaves[0].is_actor_tick_enabled())
   tip=leaves[-1].get_actor_location()+leaves[-1].get_actor_up_vector()*72.425
   print('TRACK_PLAY_OK',phase,bottom,tip)
   if step<=5:
    cam=u.GameplayStatics.get_all_actors_with_tag(w,u.Name('TrackTestCamera'))[0].capture_component2d
    rt=u.RenderingLibrary.create_render_target2d(w,960,640,u.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    cam.texture_target=rt;cam.fov_angle=78;cam.capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR;cam.capture_scene()
    u.RenderingLibrary.export_render_target(w,rt,str(P),'garage-%d.png'%int(phase*100))

  step+=1;last=now
  if step==10:finish()
 except Exception as e:
  u.log_error('TRACK_PLAY_FAILED '+repr(e));finish()
cb=u.register_slate_post_tick_callback(update)
level.editor_play_simulate()



