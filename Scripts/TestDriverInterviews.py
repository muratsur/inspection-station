"""Isolated editor PIE integration test; never saves modified test fixtures."""
import unreal as u,time,traceback
from pathlib import Path
from editor_toolset.toolsets.blueprint import BlueprintTools as B
carbp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
hudbp=u.load_asset('/Game/InspectionStation/UI/WBP_HUD')
fields=['DriverPersona','DriverName','DriverPurpose','DriverReply','DriverNotes','DriverReaction','AskedPurpose','AskedCargo','AskedHistory','DriverChallenged','Phase','GameOver','CareerShopOpen','CareerSlot','HasContraband','AnomalyType','Money','Strikes','Day','CarsThisShift','OrderDigit','EvidenceReason','EvidencePhoto','EvidenceTexture','LastMessage','ShiftEnded']
for name in fields:B.set_variable_instance_editable(carbp,name,True)
for name in ['InterviewOpen','ClipboardOpen','ClipboardVINChecked','ClipboardPaintChecked']:B.set_variable_instance_editable(hudbp,name,True)
B.compile_blueprint(carbp,True);B.compile_blueprint(hudbp,True)
u.get_default_object(carbp.generated_class()).set_editor_property('CareerSlot','InterviewAutomation_'+str(int(time.time())))
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic();stage=0;stamp=0;ending=None
out=(Path(__file__).resolve().parent.parent/'Saved/Interviews/Review');out.mkdir(exist_ok=True)

def tick(dt):
 global stage,stamp,ending
 try:
  if ending is not None:
   if time.monotonic()-ending>3:
    u.unregister_slate_post_tick_callback(cb);u.EditorPythonScripting.set_keep_python_script_alive(False);u.SystemLibrary.quit_editor()
   return
  if time.monotonic()-start>160:raise RuntimeError('Timeout stage '+str(stage))
  w=ed.get_game_world()
  if not w:return
  cars=u.GameplayStatics.get_all_actors_with_tag(w,'AuthoritativeCar')
  hs=u.WidgetLibrary.get_all_widgets_of_class(w,hudbp.generated_class(),False)
  if not cars or not hs:return
  c=cars[0];h=hs[0];p=lambda n:c.get_editor_property(n)
  def setp(**values):
   for n,v in values.items():c.set_editor_property(n,v)
  def ask(topic,vin=False,paint=False,exam=False):c.call_method('AskDriver',(topic,vin,paint,exam))
  def key(k):u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',(k,))
  pawn=u.GameplayStatics.get_player_pawn(w,0);pc=u.GameplayStatics.get_player_controller(w,0)
  if stage==0 and time.monotonic()-start>10:
   for name in ['WBP_MainMenu','WBP_ShiftBrief']:
    for m in u.WidgetLibrary.get_all_widgets_of_class(w,u.load_class(None,'/Game/InspectionStation/UI/'+name+'.'+name+'_C'),False):m.remove_from_parent()
   u.GameplayStatics.set_game_paused(w,False);u.WidgetLibrary.set_input_mode_game_only(pc);u.WidgetLibrary.set_focus_to_game_viewport()
   c.set_actor_tick_enabled(False)
   setp(Phase=1,CareerShopOpen=False,GameOver=False,ShiftEnded=False)
   pawn.set_actor_location(c.get_actor_location()+u.Vector(0,-300,100),False,False)
   pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(pawn.get_actor_location(),c.get_actor_location()+u.Vector(0,0,90)))
   assert p('DriverName') and p('DriverPurpose'), 'ResetCar must initialize driver'
   name=p('DriverName');ask(0);assert p('AskedPurpose') and p('DriverReply')==p('DriverPurpose'), {n:str(p(n)) for n in ['Phase','GameOver','CareerShopOpen','AskedPurpose','DriverReply','DriverPurpose']} | {'distance':c.get_distance_to(pawn),'available':c.call_method('CanInterview',())}
   for anomaly,word in [(1,'package'),(2,'seller'),(3,'receipt'),(4,'body shop')]:
    c.call_method('ResetDriverInterview',());setp(Phase=1,CareerShopOpen=False,HasContraband=True,AnomalyType=anomaly)
    ask(1 if anomaly==1 else 2)
    original=p('DriverReply');ask(3)
    assert not p('DriverChallenged') and 'Ask about' in p('DriverReply')
    ask(3,anomaly==2,anomaly==4,anomaly in [1,3])
    assert word in p('DriverReply') and p('DriverChallenged'),(anomaly,p('DriverReply'))
    assert original in p('DriverNotes'),'Recorded statement must survive follow-up'
   print('INTERVIEW_CONTRADICTIONS_PASS')
   # Guilt must not change initial claims for the same persona.
   setp(HasContraband=False);ask(1);clean_cargo=p('DriverReply');ask(2);clean_history=p('DriverReply')
   for anomaly in range(1,5):
    setp(HasContraband=True,AnomalyType=anomaly);ask(1);assert p('DriverReply')==clean_cargo
    ask(2);assert p('DriverReply')==clean_history
   setp(HasContraband=False);ask(3,True,True,True);assert 'account I can give' in p('DriverReply')
   print('INTERVIEW_NO_GUILT_LEAK_PASS')
   before=p('DriverReply');setp(Phase=2);ask(0);assert p('DriverReply')==before
   setp(Phase=1,CareerShopOpen=True);ask(0);assert p('DriverReply')==before
   setp(CareerShopOpen=False,GameOver=True);ask(0);assert p('DriverReply')==before
   setp(GameOver=False)
   loc=pawn.get_actor_location();pawn.set_actor_location(loc+u.Vector(2000,0,0),False,False);ask(0);assert p('DriverReply')==before
   pawn.set_actor_location(loc,False,False)
   print('INTERVIEW_AVAILABILITY_GUARDS_PASS')
   c.call_method('ResetDriverInterview',());setp(HasContraband=True,AnomalyType=4)
   h.set_editor_property('ClipboardPaintChecked',True)
   key('T');stage=1;stamp=time.monotonic()
  elif stage==1 and time.monotonic()-stamp>.5:
   assert h.get_editor_property('InterviewOpen') and not h.get_editor_property('ClipboardOpen')
   key('Six');stage=2;stamp=time.monotonic()
  elif stage==2 and time.monotonic()-stamp>.4:
   assert p('AskedPurpose');key('Seven');stage=3;stamp=time.monotonic()
  elif stage==3 and time.monotonic()-stamp>.4:
   assert p('AskedCargo');key('Eight');stage=4;stamp=time.monotonic()
  elif stage==4 and time.monotonic()-stamp>.4:
   assert p('AskedHistory');key('Nine');stage=5;stamp=time.monotonic()
  elif stage==5 and time.monotonic()-stamp>.5:
   assert 'body shop' in p('DriverReply') and p('DriverChallenged')
   u.SystemLibrary.execute_console_command(w,'Shot showui filename='+str(out/'interview.png').replace('\\','/'))
   print('INTERVIEW_KEYBOARD_PASS');stage=6;stamp=time.monotonic()
  elif stage==6 and time.monotonic()-stamp>1:
   key('Tab');stage=7;stamp=time.monotonic()
  elif stage==7 and time.monotonic()-stamp>.4:
   assert not h.get_editor_property('InterviewOpen') and h.get_editor_property('ClipboardOpen')
   setp(Money=400,Strikes=0,Day=1,CarsThisShift=0,OrderDigit=0,HasContraband=False,EvidenceReason=0,EvidencePhoto=0)
   old=p('DriverReaction');c.call_method('Report',(True,))
   assert p('Money')==400 and p('DriverReaction')==old,'Blocked seizure cannot trigger reaction'
   c.call_method('Report',(False,))
   assert p('Money')==450 and p('DriverReaction') and '\nDRIVER:' in str(p('LastMessage'))
   assert '\\n' not in p('DriverNotes') and not c.get_editor_property('EvidenceNotice')
   stage=8;stamp=time.monotonic()
  elif stage==8 and time.monotonic()-stamp>.6:
   u.SystemLibrary.execute_console_command(w,'Shot showui filename='+str(out/'reaction.png').replace('\\','/'))
   print('INTERVIEW_VERDICT_REACTION_PASS');stage=9;stamp=time.monotonic()
  elif stage==9 and time.monotonic()-stamp>1:
   c.call_method('ResetCar',())
   assert not p('AskedPurpose') and not p('AskedHistory') and not p('AskedCargo') and not p('DriverChallenged')
   assert p('DriverReaction')=='' and 'No statement' in p('DriverNotes')
   print('INTERVIEW_CUSTOMER_RESET_PASS');print('DRIVER_INTERVIEWS_SUITE_PASS')
   level.editor_request_end_play();ending=time.monotonic()
 except Exception:
  print('DRIVER_INTERVIEWS_SUITE_FAIL '+traceback.format_exc())
  level.editor_request_end_play();ending=time.monotonic()
cb=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()

