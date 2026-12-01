import unreal as u,time,traceback
from pathlib import Path
from editor_toolset.toolsets.blueprint import BlueprintTools as BP
level=u.get_editor_subsystem(u.LevelEditorSubsystem);ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
carbp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
for name in ['CareerSlot','Phase','HasContraband','AnomalyType','Day','OrderDigit','VINNum','Money','Score','Strikes','CarsThisShift','CorrectThisShift','GameOver','ShiftEnded','EvidenceReason','EvidencePhoto','EvidenceTexture','EvidenceNotice']:
 BP.set_variable_instance_editable(carbp,name,True)
BP.compile_blueprint(carbp)
u.get_default_object(carbp.generated_class()).set_editor_property('CareerSlot','EvidenceAutomation_'+str(int(time.time())))
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic();stage=0;stamp=0;ending=None;casesdone=False
out=Path('D:/Projects/InspectionStation/Saved/EvidenceReview');out.mkdir(exist_ok=True)
def finish():
 global ending
 level.editor_request_end_play();ending=time.monotonic()
def press(k):assert u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',(k,))
def tick(dt):
 global stage,stamp,ending,casesdone
 try:
  if ending is not None:
   if time.monotonic()-ending>3:
    u.unregister_slate_post_tick_callback(cb);u.EditorPythonScripting.set_keep_python_script_alive(False);u.SystemLibrary.quit_editor()
   return
  if time.monotonic()-start>150:raise RuntimeError('timeout stage '+str(stage))
  w=ed.get_game_world()
  if not w:return
  u.GameplayStatics.set_game_paused(w,False)
  cars=u.GameplayStatics.get_all_actors_with_tag(w,'AuthoritativeCar')
  if not cars:return
  c=cars[0];phase=c.get_editor_property('Phase');t=u.GameplayStatics.get_time_seconds(w)
  hs=u.WidgetLibrary.get_all_widgets_of_class(w,u.load_class(None,'/Game/InspectionStation/UI/WBP_HUD.WBP_HUD_C'),False)
  if not hs:return
  h=hs[0];pc=u.GameplayStatics.get_player_controller(w,0);pawn=u.GameplayStatics.get_player_pawn(w,0)
  def cp(n):return c.get_editor_property(n)
  def hp(n):return h.get_editor_property(n)
  def setup(anomaly=1,day=1,reason=1,order=0,vin=1234):
   for n,v in dict(Phase=1,HasContraband=anomaly>0,AnomalyType=anomaly,Day=day,OrderDigit=order,VINNum=vin,Money=400,Score=0,Strikes=0,CarsThisShift=0,CorrectThisShift=0,GameOver=False,ShiftEnded=False,EvidenceReason=reason,EvidencePhoto=1,EvidenceTexture=hp('PhotoTexture1'),EvidenceNotice='').items():c.set_editor_property(n,v)
  if stage==0:
   for path in ['WBP_MainMenu','WBP_ShiftBrief']:
    for m in u.WidgetLibrary.get_all_widgets_of_class(w,u.load_class(None,'/Game/InspectionStation/UI/'+path+'.'+path+'_C'),False):m.remove_from_parent()
   u.WidgetLibrary.set_input_mode_game_only(pc);u.WidgetLibrary.set_focus_to_game_viewport();pc.set_editor_property('show_mouse_cursor',False);stage=1
  elif stage==1 and phase==1:
   p=c.get_actor_location();pawn.set_actor_location(p+u.Vector(0,-330,100),False,False)
   pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(p+u.Vector(0,-330,160),p+u.Vector(0,0,100)))
   setup();c.set_editor_property('EvidenceReason',0);c.set_editor_property('EvidencePhoto',0);c.set_editor_property('EvidenceTexture',None)
   press('R');stage=2;stamp=t
  elif stage==2 and t-stamp>.4:
   assert phase==1 and cp('Money')==400 and cp('Strikes')==0,'Missing evidence changed verdict or car phase'
   assert 'BLOCKED' in cp('EvidenceNotice');print('EVIDENCE_MISSING_GATE_PASS')
   press('Tab');stage=3;stamp=t
  elif stage==3 and t-stamp>.3:
   press('Q');stage=4;stamp=t
  elif stage==4 and t-stamp>.3:
   assert cp('EvidenceReason')==1,'Q reason cycle failed'
   press('V');stage=5;stamp=t
  elif stage==5 and t-stamp>.3:
   assert cp('EvidencePhoto')==0 and cp('EvidenceTexture') is None
   press('C');stage=6;stamp=t
  elif stage==6 and t-stamp>.7:
   assert hp('PhotoCount')==1
   press('V');stage=7;stamp=t
  elif stage==7 and t-stamp>.4:
   assert cp('EvidencePhoto')==1 and cp('EvidenceTexture')==hp('PhotoTexture1')
   print('EVIDENCE_REASON_AND_PHOTO_KEYS_PASS')
   press('Q');stage=70;stamp=t
  elif stage==70 and t-stamp>.3:
   assert cp('EvidenceReason')==2 and cp('EvidencePhoto')==0 and cp('EvidenceTexture') is None,('Reason change',cp('EvidenceReason'),cp('EvidencePhoto'),phase,hp('EvidenceQHandled'))
   print('EVIDENCE_REASON_CHANGE_CLEARS_PHOTO_PASS')
   c.set_editor_property('EvidenceReason',1);press('V');stage=71;stamp=t
  elif stage==71 and t-stamp>.4:
   assert cp('EvidencePhoto')==1
   u.SystemLibrary.execute_console_command(w,'Shot showui filename='+str(out/'attached.png').replace('\\','/'))
   stage=8;stamp=t
  elif stage==8 and t-stamp>.7:
   press('R');stage=9;stamp=t
  elif stage==9 and t-stamp>.3:
   assert cp('LastGood') and cp('Money')==450 and phase==2
   assert 'FILED: CONTRABAND | PHOTO 1' in str(cp('LastMessage'))
   print('EVIDENCE_KEYBOARD_SUBMISSION_PASS')
   u.SystemLibrary.execute_console_command(w,'Shot showui filename='+str(out/'verdict.png').replace('\\','/'))
   c.call_method('Report',(True,));assert cp('Money')==450,'Duplicate submission charged twice'
   stage=10;stamp=t
  elif stage==10 and t-stamp>.8:
   for label,anomaly,day,reason,order,vin,accused,expected in [
    ('vin',2,2,2,0,1234,True,True),('paint',4,3,4,0,1234,True,True),('wheel',3,3,3,0,1234,True,True),
    ('standing_order',0,1,5,5,5500,True,True),('wrong_reason',1,1,2,0,1234,True,False),
    ('clean_seizure',0,1,1,0,1234,True,False),('outside_directive',2,1,2,0,1234,True,False),
    ('clean_pass',0,1,0,0,1234,False,True),('missed_contraband',1,1,0,0,1234,False,False),
    ('directive_release',2,1,0,0,1234,False,True)]:
    setup(anomaly,day,reason,order,vin);c.call_method('Report',(accused,))
    assert cp('LastGood')==expected,(label,cp('LastGood'),str(cp('LastMessage')))
    assert cp('Money')==(450 if expected else 300),(label,cp('Money'))
    assert cp('Strikes')==(0 if expected else 1)
    if label=='wrong_reason':assert 'WRONG REASON' in str(cp('LastMessage'))
    print('EVIDENCE_RULE_PASS '+label)
   c.call_method('ResetCar',());stage=13;stamp=t
  elif stage==13 and t-stamp>.4:
   assert cp('EvidenceReason')==0 and cp('EvidencePhoto')==0 and cp('EvidenceTexture') is None and cp('EvidenceNotice')==''
   assert hp('PhotoCount')==0
   print('EVIDENCE_CUSTOMER_RESET_PASS');print('EVIDENCE_SUITE_PASS');finish()
 except Exception:
  u.log_error('EVIDENCE_TEST_FAILURE '+traceback.format_exc());finish()
cb=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()
