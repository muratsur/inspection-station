"""Verify BeginPlay restores the isolated career produced by TestCareerProgression."""
import unreal as u,time,traceback
from pathlib import Path
from editor_toolset.toolsets.blueprint import BlueprintTools as BP
files=list(Path('D:/Projects/InspectionStation/Saved/SaveGames').glob('CareerAutomation_*.sav'))
assert files,'Run TestCareerProgression first'
slot=max(files,key=lambda p:p.stat().st_mtime).stem
b=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
for n in ['CareerSlot','Money','Day','ScannerOwned','LampOwned','LastShiftDay']:BP.set_variable_instance_editable(b,n,True)
BP.compile_blueprint(b);u.get_default_object(b.generated_class()).set_editor_property('CareerSlot',slot)
level=u.get_editor_subsystem(u.LevelEditorSubsystem);ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic();ending=None
def tick(dt):
 global ending
 if ending:
  if time.monotonic()-ending>3:
   u.unregister_slate_post_tick_callback(cb);u.EditorPythonScripting.set_keep_python_script_alive(False);u.SystemLibrary.quit_editor()
  return
 if time.monotonic()-start<8:return
 try:
  w=ed.get_game_world();cars=u.GameplayStatics.get_all_actors_with_tag(w,'AuthoritativeCar');assert cars
  c=cars[0];values={n:c.get_editor_property(n) for n in ['Money','Day','ScannerOwned','LampOwned','LastShiftDay']}
  assert values==dict(Money=250,Day=2,ScannerOwned=True,LampOwned=True,LastShiftDay=1),values
  print('CAREER_PROCESS_RESTART_PASS '+str(values))
 except Exception:u.log_error('CAREER_RESTART_FAILURE '+traceback.format_exc())
 level.editor_request_end_play();ending=time.monotonic()
cb=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play()
