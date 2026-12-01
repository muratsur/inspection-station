"""Exercise both workshop decisions using real transfer movement and HUD input."""
import time
import traceback
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

car_bp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
hud_bp=u.load_asset('/Game/InspectionStation/UI/WBP_HUD')
fields='CareerSlot SecondaryStage OriginalOrder WorkshopCopyError Phase LaneX VariantIdx AnomalyType UnderbodyCase Money LastGood Day OrderDigit GameOver ShiftEnded CareerShopOpen TrueVIN ReceiptVIN ReceiptMark EvidenceReason EvidencePhoto EvidenceTexture DriverNotes'.split()
for name in fields:
    B.set_variable_instance_editable(car_bp,name,True)
B.compile_blueprint(car_bp,True)
u.get_default_object(car_bp.generated_class()).set_editor_property('CareerSlot','SecondaryQA'+str(time.time_ns()))
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
u.EditorPythonScripting.set_keep_python_script_alive(True)
stage=case=0
last=start=time.monotonic()
def tick(dt):
    global stage,case,last,identity,balance
    if time.monotonic()-last<1.5:return
    try:
        if stage<0:
            u.unregister_slate_post_tick_callback(callback)
            u.EditorPythonScripting.set_keep_python_script_alive(False)
            u.SystemLibrary.quit_editor()
            return
        assert time.monotonic()-start<300,(stage,case)
        world=ed.get_game_world()
        if not world:return
        car=u.GameplayStatics.get_actor_of_class(world,car_bp.generated_class())
        pawn=u.GameplayStatics.get_player_pawn(world,0)
        pc=u.GameplayStatics.get_player_controller(world,0)
        prop=car.get_editor_property
        setprop=car.set_editor_property
        key=lambda name:u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',(name,))
        if stage==0:
            if case==0:
                for n in ['WBP_MainMenu','WBP_ShiftBrief']:
                    cls=u.load_class(None,'/Game/InspectionStation/UI/'+n+'.'+n+'_C')
                    for widget in u.WidgetLibrary.get_all_widgets_of_class(world,cls,False):widget.remove_from_parent()
                u.GameplayStatics.set_game_paused(world,False)
                u.WidgetLibrary.set_input_mode_game_only(pc)
                u.WidgetLibrary.set_focus_to_game_viewport()
            for i in range(800):
                car.call_method('ResetCar',())
                if prop('LaneX')==450 and prop('VariantIdx')==2 and prop('AnomalyType')==2:break
            else:raise RuntimeError('customer generation')
            assert prop('SecondaryStage')==0 and not prop('OriginalOrder')
            for n,v in [('Phase',1),('Day',2),('OrderDigit',0),('CareerShopOpen',False),('GameOver',False),('ShiftEnded',False),('WorkshopCopyError',case==0)]:
                setprop(n,v)
            car.set_actor_location(u.Vector(450,460,0),False,True)
            pawn.set_actor_location(u.Vector(610,350,98),False,True)
            car.call_method('FitExhaustCase',())
        elif stage==1:
            assert prop('UnderbodyCase'),(prop('LaneX'),prop('VariantIdx'),prop('AnomalyType'),prop('Phase'))
            car.call_method('MarkReceiptVIN',())
            setprop('EvidencePhoto',1)
            setprop('EvidenceTexture',u.RenderingLibrary.create_render_target2d(world,64,64))
            setprop('DriverNotes','Driver presented paid receipt.')
            identity=(prop('TrueVIN'),prop('ReceiptVIN'))
            balance=prop('Money')
            key('B')
        elif stage==2:
            assert prop('SecondaryStage') in (1,2),(prop('SecondaryStage'),prop('Phase'))
            car.call_method('ReferToSecondary',())
            car.call_method('Report',(False,))
            assert prop('Money')==balance
        elif stage==3:
            if prop('SecondaryStage')==1:
                if time.monotonic()-last>30:raise AssertionError(('transfer stalled',car.get_actor_location(),pawn.get_actor_location(),prop('Phase')))
                return
            assert prop('SecondaryStage')==2 and car.get_actor_location().y>=1230
            door=u.GameplayStatics.get_all_actors_with_tag(world,'EntryDoor')[0]
            assert car.get_actor_location().y-door.get_actor_location().y>330
            print('SECONDARY_PARKING',car.get_actor_location(),door.get_actor_location(),pawn.get_actor_location())
            assert (prop('TrueVIN'),prop('ReceiptVIN'))==identity
            assert prop('ReceiptMark')==2 and prop('EvidencePhoto')==1 and prop('EvidenceTexture') and prop('DriverNotes')=='Driver presented paid receipt.'
            car.call_method('RequestOriginalOrder',())
            assert prop('SecondaryStage')==2
            pawn.set_actor_location(car.get_actor_location()+u.Vector(175,-80,98),False,True)
            key('K')
        elif stage==4:
            assert prop('SecondaryStage')==3,(prop('SecondaryStage'),car.get_actor_location(),pawn.get_actor_location())
            assert identity[case] in prop('OriginalOrder')
            assert prop('AnomalyType')==(0 if case==0 else 2)
            car.call_method('Report',(case==1,))
            assert prop('Phase')==2 and prop('LastGood') and prop('Money')>balance,(prop('Phase'),prop('LastGood'),prop('Money'))
            paid=prop('Money')
            car.call_method('Report',(case==1,))
            assert prop('Money')==paid
            print('SECONDARY_CASE_PASS',case,identity)
            pawn.set_actor_location(u.Vector(610,350,98),False,True)
        elif stage==5:
            if prop('SecondaryStage')==3:
                if time.monotonic()-last>35:raise AssertionError(('handoff stalled',prop('Phase'),car.get_actor_location(),pawn.get_actor_location()))
                return
            assert prop('SecondaryStage')==0 and not prop('OriginalOrder')
            case+=1
            if case==2:
                print('SECONDARY_PIE_PASS')
                stage=-2
            else:stage=-1
        stage+=1
        last=time.monotonic()
    except Exception:
        print('SECONDARY_PIE_FAIL',stage,case,traceback.format_exc())
        stage=-1
callback=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()

