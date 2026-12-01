import unreal as u,time,traceback,json
from pathlib import Path
from editor_toolset.toolsets.blueprint import BlueprintTools as BP
level=u.get_editor_subsystem(u.LevelEditorSubsystem);ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
bp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
fields=['Money','Day','Score','Strikes','CarsThisShift','CorrectThisShift','OrderDigit','CareerVersion','ScannerOwned','LampOwned','LastShiftDay','LastShiftCars','LastShiftCorrect','LastShiftClosing','CareerNotice','CareerSlot','CareerShopOpen','LampActive','Phase','GameOver','ShiftEnded','AnomalyType','HasContraband','EvidenceReason','EvidencePhoto','EvidenceTexture']
for n in fields:BP.set_variable_instance_editable(bp,n,True)
g=BP.add_function_graph(bp,'TestShowCareerDesk')
BP.write_graph_dsl(g,'(fn TestShowCareerDesk () (bind desk (UserInterface|CreateWidget :Class "/Game/InspectionStation/UI/WBP_ShiftBrief.WBP_ShiftBrief_C")) (UserInterface|Viewport|AddToViewport :self desk :ZOrder 20))')
BP.compile_blueprint(bp)
# An isolated slot avoids modifying the player's career.
slot='CareerAutomation_'+str(int(time.time()))
u.get_default_object(bp.generated_class()).set_editor_property('CareerSlot',slot)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic();stage=0;stamp=0;ending=None
out=Path('D:/Projects/InspectionStation/Saved/Career/Review');out.mkdir(exist_ok=True)
def finish():
 global ending
 level.editor_request_end_play();ending=time.monotonic()
def tick(dt):
 global stage,stamp,ending
 try:
  if ending is not None:
   if time.monotonic()-ending>3:
    u.unregister_slate_post_tick_callback(cb);u.EditorPythonScripting.set_keep_python_script_alive(False);u.SystemLibrary.quit_editor()
   return
  if time.monotonic()-start>150:raise RuntimeError('timeout '+str(stage))
  w=ed.get_game_world()
  if not w:return
  cars=u.GameplayStatics.get_all_actors_with_tag(w,'AuthoritativeCar')
  if not cars:return
  c=cars[0];p=lambda n:c.get_editor_property(n)
  def setp(**kw):
   for n,v in kw.items():c.set_editor_property(n,v)
  hs=u.WidgetLibrary.get_all_widgets_of_class(w,u.load_class(None,'/Game/InspectionStation/UI/WBP_HUD.WBP_HUD_C'),False)
  if not hs:return
  h=hs[0];pc=u.GameplayStatics.get_player_controller(w,0)
  if stage==0 and time.monotonic()-start>10:
   assert p('Money')==400 and not p('ScannerOwned') and not p('LampOwned')
   setp(CareerSlot=slot,CareerShopOpen=True)
   c.call_method('BuyScanner',());assert p('Money')==250 and p('ScannerOwned')
   c.call_method('BuyScanner',());assert p('Money')==250
   c.call_method('BuyLamp',());assert p('Money')==150 and p('LampOwned')
   assert u.GameplayStatics.does_save_game_exist(slot,0)
   print('CAREER_PURCHASE_AND_DUPLICATE_PASS')
   setp(Money=5,ScannerOwned=False,LampOwned=False)
   c.call_method('LoadCareer',());assert p('Money')==150 and p('ScannerOwned') and p('LampOwned'),[(n,p(n)) for n in fields[:10]]
   print('CAREER_RELOAD_PASS')
   setp(Money=10,ScannerOwned=False)
   c.call_method('BuyScanner',());assert p('Money')==10 and not p('ScannerOwned')
   setp(Money=500,CareerShopOpen=False)
   c.call_method('BuyScanner',());assert p('Money')==500 and not p('ScannerOwned')
   print('CAREER_PURCHASE_GUARDS_PASS')
   setp(ScannerOwned=True,Money=400,Day=1,Strikes=0,CarsThisShift=3,CorrectThisShift=3,Phase=1,GameOver=False,AnomalyType=0,HasContraband=False)
   c.call_method('Report',(False,))
   assert p('LastShiftDay')==1 and p('LastShiftCars')==4 and p('LastShiftCorrect')==4
   assert p('LastShiftClosing')==250 and p('Money')==250 and p('Day')==2
   assert p('CarsThisShift')==0 and p('CorrectThisShift')==0
   print('CAREER_SHIFT_ACCOUNTING_PASS')
   c.call_method('ApplyCareerLamp',());c.call_method('ApplyCareerLamp',())
   pawn=u.GameplayStatics.get_player_pawn(w,0)
   lamps=pawn.get_components_by_class(u.PointLightComponent)
   assert p('LampActive') and len(lamps)==1 and lamps[0].get_editor_property('intensity')==1200
   print('CAREER_LAMP_PASS')
   for name in ['WBP_MainMenu','WBP_ShiftBrief']:
    for m in u.WidgetLibrary.get_all_widgets_of_class(w,u.load_class(None,'/Game/InspectionStation/UI/'+name+'.'+name+'_C'),False):m.remove_from_parent()
   c.call_method('TestShowCareerDesk',())
   brief=u.WidgetLibrary.get_all_widgets_of_class(w,u.load_class(None,'/Game/InspectionStation/UI/WBP_ShiftBrief.WBP_ShiftBrief_C'),False)[0]
   brief.call_method('RefreshCareer',())
   assert p('CareerShopOpen')
   u.WidgetLibrary.set_focus_to_game_viewport()
   stage=15;stamp=time.monotonic()
  elif stage==15 and time.monotonic()-stamp>1:
   u.SystemLibrary.execute_console_command(w,'Shot showui filename='+str(out/'career_desk.png').replace('\\','/'))
   stage=1;stamp=time.monotonic()
  elif stage==1 and time.monotonic()-stamp>1:
   for m in u.WidgetLibrary.get_all_widgets_of_class(w,u.load_class(None,'/Game/InspectionStation/UI/WBP_ShiftBrief.WBP_ShiftBrief_C'),False):
    m.call_method('CloseCareerDesk',());m.remove_from_parent()
   assert not p('CareerShopOpen')
   u.GameplayStatics.set_game_paused(w,False)
   u.WidgetLibrary.set_input_mode_game_only(pc);u.WidgetLibrary.set_focus_to_game_viewport()
   setp(Phase=1,ShiftEnded=False,ScannerOwned=True)
   c.set_actor_tick_enabled(False)
   pawn=u.GameplayStatics.get_player_pawn(w,0);pawn.set_actor_location(c.get_actor_location()+u.Vector(0,-300,100),False,False)
   pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(pawn.get_actor_location(),c.get_actor_location()+u.Vector(0,0,100)))
   u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',('Tab',))
   stage=2;stamp=time.monotonic()
  elif stage==2 and time.monotonic()-stamp>.4:
   u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',('G',));stage=3;stamp=time.monotonic()
  elif stage==3 and time.monotonic()-stamp>.5:
   assert h.get_editor_property('ClipboardVINChecked') and h.get_editor_property('ClipboardPaintChecked'),('scanner failed',h.get_editor_property('ClipboardOpen'),p('Phase'),p('ScannerOwned'),c.get_distance_to(u.GameplayStatics.get_player_pawn(w,0)),p('CareerNotice'))
   print('CAREER_SCANNER_PASS');print('CAREER_SUITE_PASS');finish()
 except Exception:
  u.log_error('CAREER_TEST_FAILURE '+traceback.format_exc());finish()
cb=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()

