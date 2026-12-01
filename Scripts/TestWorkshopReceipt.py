"""Run clean, wrong-VIN and parcel receipts through the garage's normal inputs."""
from pathlib import Path
import time
import traceback
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

review=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/'RepairReceipt/Review'
review.mkdir(parents=True,exist_ok=True)
carbp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
hudbp=u.load_asset('/Game/InspectionStation/UI/WBP_HUD')
for fields,bp in [(['CareerSlot','VariantIdx','LaneX','AnomalyType','UnderbodyCase','Phase','CareerShopOpen','GameOver','ShiftEnded','EvidencePhoto','EvidenceReason','BracketPhoto','DriverReply','DriverChallenged','Day','OrderDigit','LastGood','ReceiptVIN','TrueVIN','ManifestVIN','ReceiptMark','ReceiptVINCompared'],carbp),(['ReceiptOpen','ClipboardOpen'],hudbp)]:
    for f in fields:B.set_variable_instance_editable(bp,f,True)
    B.compile_blueprint(bp,True)
u.get_default_object(carbp.generated_class()).set_editor_property('CareerSlot','ReceiptQA'+str(time.time_ns()))
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
u.EditorPythonScripting.set_keep_python_script_alive(True)
cases=[0,2,1]
stage=idx=0
stamp=start=time.monotonic()
def tick(dt):
    global stage,idx,stamp
    if time.monotonic()-stamp<1.75:return
    try:
        if stage==-1:
            u.unregister_slate_post_tick_callback(cb)
            u.EditorPythonScripting.set_keep_python_script_alive(False)
            u.SystemLibrary.quit_editor()
            return
        assert time.monotonic()-start<320,(idx,stage)
        w=ed.get_game_world()
        if not w:return
        c=u.GameplayStatics.get_actor_of_class(w,carbp.generated_class())
        hud=u.WidgetLibrary.get_all_widgets_of_class(w,hudbp.generated_class(),False)[0]
        pc=u.GameplayStatics.get_player_controller(w,0)
        pawn=u.GameplayStatics.get_player_pawn(w,0)
        p=c.get_editor_property
        hp=hud.get_editor_property
        key=lambda k:u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',(k,))
        ask=lambda n:c.call_method('AskDriver',(n,False,False,False))
        case=cases[idx]
        parts={m.get_name():m for m in c.get_components_by_class(u.SceneComponent)}
        if stage==0:
            if idx==0:
                for name in ['WBP_MainMenu','WBP_ShiftBrief']:
                    cls=u.load_class(None,'/Game/InspectionStation/UI/'+name+'.'+name+'_C')
                    for widget in u.WidgetLibrary.get_all_widgets_of_class(w,cls,False):widget.remove_from_parent()
                u.GameplayStatics.set_game_paused(w,False)
                u.WidgetLibrary.set_input_mode_game_only(pc)
                u.WidgetLibrary.set_focus_to_game_viewport()
            for repeat in range(450):
                c.call_method('ResetCar',())
                if p('LaneX')==450 and p('VariantIdx')==2 and p('AnomalyType')==case:break
            else:raise AssertionError('case unavailable')
            assert p('ReceiptMark')==0 and not p('ReceiptVINCompared')
        elif stage==1:
            for n,v in [('Phase',1),('CareerShopOpen',False),('GameOver',False),('ShiftEnded',False),('Day',2),('OrderDigit',0)]:c.set_editor_property(n,v)
            c.set_actor_location(u.Vector(450,460,0),False,True)
            pawn.set_actor_location(u.Vector(515,610,98),False,True)
        elif stage==2:
            assert p('UnderbodyCase') and p('ManifestVIN')==p('TrueVIN')
            assert (p('ReceiptVIN')!=p('TrueVIN'))==(case==2)
            assert parts['WrappedPacket'].is_visible()==(case==1)
            ask(2)
            assert 'receipt' in p('DriverReply'),p('DriverReply')
            if not hp('ClipboardOpen'):key('Tab')
        elif stage==3:key('J')
        elif stage==4:
            assert hp('ReceiptOpen') and hp('WorkshopReceipt').is_visible()
            assert p('ReceiptVIN') in str(hp('ReceiptIdentification').get_text())
            key('Z')
        elif stage==5:
            assert p('ReceiptMark')==2 and p('EvidenceReason')==2
            ask(3)
            assert not p('DriverChallenged')
            key('One')
        elif stage==6:
            assert p('ReceiptVINCompared') and p('TrueVIN') in str(hp('ReceiptIdentification').get_text())
            ask(3)
            assert ('wrong one' if case==2 else 'for this SUV') in p('DriverReply')
            if case==2:
                u.SystemLibrary.execute_console_command(w,'Shot showui filename='+str(review/'receipt.png').replace(chr(92),'/'))
        elif stage==6.5:
            key('BackSpace')
        elif stage==7:
            assert p('ReceiptMark')==0 and p('EvidenceReason')==0
            if case:key('Z' if case==2 else 'X')
        elif stage==8:
            assert p('ReceiptMark')==case
            key('Tab')
        elif stage==9:
            assert not hp('ReceiptOpen') and not hp('WorkshopReceipt').is_visible()
            if case==1:key('G')
        elif stage==10:
            if case:
                aim=parts['ExhaustRepair' if case==1 else 'VINText'].get_world_location()
                offset=u.Vector(26,36,0) if case==1 else u.Vector(85,85,0)
                pawn.set_actor_location(u.Vector(aim.x+offset.x,aim.y+offset.y,98),False,True)
                pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(pawn.get_actor_location()+u.Vector(0,0,62),aim))
        elif stage==11:
            if case:key('C')
        elif stage==12:
            if case:key('Tab')
        elif stage==13:
            if case:key('V')
        elif stage==14:
            if case:
                assert p('EvidencePhoto')>0
                if case==1:
                    assert p('BracketPhoto')==p('EvidencePhoto')
                    ask(3)
                    assert 'taped parcel' in p('DriverReply')
                key('Tab')
        elif stage==15:
            if case==1:key('G')
        elif stage==16:
            # The release interlock stays active until the carriage finishes lowering.
            if case==1 and c.get_actor_location().z>0.01:return
            if case==1:
                arms=u.GameplayStatics.get_all_actors_with_tag(w,'LiftCarriage')
                if any(a.get_actor_location().z>0.01 for a in arms):return
            c.call_method('Report',(bool(case),))
            assert p('Phase')==2 and p('LastGood'),(case,p('Phase'),p('LastGood'))
            print('RECEIPT_TEST_CASE_PASS',case)
            idx+=1
            if idx==len(cases):
                print('RECEIPT_TEST_PASS')
                level.editor_request_end_play()
                stage=-2
            else:stage=-1
        stage+=0.5 if stage in (6,6.5) else 1
        stamp=time.monotonic()
    except Exception:
        print('RECEIPT_TEST_FAIL',idx,stage,traceback.format_exc())
        level.editor_request_end_play()
        stage=-1
        stamp=time.monotonic()
cb=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()


