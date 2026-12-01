"""Play the brake bay through HUD inputs with isolated customers and career save."""
import time
import traceback
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
base='/Game/InspectionStation/'
carbp=u.load_asset(base+'Blueprints/BP_InspectableCar')
hudbp=u.load_asset(base+'UI/WBP_HUD')
for bp,names in [(carbp,'BrakeStage BrakeClock BrakeWeakRight BrakeSlip BrakeLeftN BrakeRightN Phase LaneX VariantIdx CareerSlot GameOver ShiftEnded CareerShopOpen Day OrderDigit Money LastGood TrueVIN LastMessage CarMesh BnFLWheel BnFRWheel BnRLWheel BnRRWheel AnomalyType'),(hudbp,'ClipboardOpen')]:
    for n in names.split():B.set_variable_instance_editable(bp,n,True)
    B.compile_blueprint(bp,True)
u.get_default_object(carbp.generated_class()).set_editor_property('CareerSlot','BrakeQA'+str(time.time_ns()))
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level(base+'Maps/Lvl_Garage')
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
u.EditorPythonScripting.set_keep_python_script_alive(True)
stage=case=0
last=start=time.monotonic()
def same(a,b,eps):
    return all(abs((getattr(a,k)-getattr(b,k)+180)%360-180)<=eps for k in ('roll','pitch','yaw'))

def tick(dt):
    global stage,case,last,poses,drum_rot,money,vin
    if time.monotonic()-last<.40:return
    try:
        if stage==-1:
            level.editor_request_end_play()
            stage=-3
            last=time.monotonic()
            return
        if stage==-3:
            if ed.get_game_world() or time.monotonic()-last<3:return
            u.unregister_slate_post_tick_callback(cb)
            u.EditorPythonScripting.set_keep_python_script_alive(False)
            u.SystemLibrary.quit_editor()
            return
        assert time.monotonic()-start<240,(case,stage)
        w=ed.get_game_world()
        if not w:return
        c=u.GameplayStatics.get_actor_of_class(w,carbp.generated_class())
        hud=u.WidgetLibrary.get_all_widgets_of_class(w,hudbp.generated_class(),False)[0]
        pawn=u.GameplayStatics.get_player_pawn(w,0)
        pc=u.GameplayStatics.get_player_controller(w,0)
        p=c.get_editor_property
        setprop=c.set_editor_property
        key=lambda k:u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',(k,))
        drums=u.GameplayStatics.get_all_actors_with_tag(w,'BrakeDrum')
        def wheels():
            m=p('CarMesh')
            return [m.get_bone_rotation_by_name(p('Bn'+side+'Wheel'),u.BoneSpaces.COMPONENT_SPACE) for side in ['FL','FR','RL','RR']]
        if stage==0:
            if case==0:
                for n in ['WBP_MainMenu','WBP_ShiftBrief']:
                    cls=u.load_class(None,base+'UI/'+n+'.'+n+'_C')
                    for widget in u.WidgetLibrary.get_all_widgets_of_class(w,cls,False):widget.remove_from_parent()
                u.GameplayStatics.set_game_paused(w,False)
                u.WidgetLibrary.set_input_mode_game_only(pc)
                u.WidgetLibrary.set_focus_to_game_viewport()
            for i in range(700):
                c.call_method('ResetCar',())
                if p('LaneX')==150 and p('VariantIdx')==1+(case%2) and p('AnomalyType')==0:break
            else:raise AssertionError('clean roller-lane customer')
            assert not p('BrakeSlip') and p('BrakeStage')==0
            for n,v in [('GameOver',False),('ShiftEnded',False),('CareerShopOpen',False),('Day',2),('OrderDigit',0),('BrakeWeakRight',case!=0)]:setprop(n,v)
            pawn.set_actor_location(u.Vector(-30,420,98),False,True)
            assert len(drums)==4
        elif stage==1:
            if p('Phase')!=1:
                assert time.monotonic()-last<45,('arrival',c.get_actor_location(),p('Phase'));return
            money=p('Money');vin=p('TrueVIN')
            print('BRAKE_PARKED',case,c.get_actor_location(),c.get_actor_rotation())
            if case==0:
                c.set_actor_location(c.get_actor_location()+u.Vector(55,0,0),False,True)
            key('Y')
        elif stage==2:
            if case==0:
                assert p('BrakeStage')==3 and not p('BrakeSlip'),('alignment',p('BrakeStage'))
                key('Y')
            poses=wheels();drum_rot=drums[0].get_actor_rotation()
        elif stage==3:
            if p('BrakeStage')==4:
                assert time.monotonic()-last<10
                poses=wheels();drum_rot=drums[0].get_actor_rotation()
                return
            assert p('BrakeStage')==1,(case,p('BrakeStage'),c.get_actor_location(),p('BrakeClock'))
            if p('BrakeClock')<0.6:
                assert time.monotonic()-last<12
                return
            now=wheels()
            assert all(not same(now[i],poses[i],.5) for i in (0,1)),('stationary front wheels',poses,now)
            assert all(same(now[i],poses[i],.1) for i in (2,3)),('rear wheels moved',poses,now)
            assert not same(drums[0].get_actor_rotation(),drum_rot,.5)
            c.call_method('Report',(False,))
            assert p('Phase')==1 and p('Money')==money
            if case==1:
                pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(pawn.get_actor_location()+u.Vector(0,0,62),u.Vector(83,311,35)))
                out=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/'BrakeBay/Review'
                out.mkdir(parents=True,exist_ok=True)
                u.SystemLibrary.execute_console_command(w,'Shot showui filename='+str(out/'front-axle.png').replace(chr(92),'/'))
        elif stage==4:
            if p('BrakeStage')==1:
                assert time.monotonic()-last<12;return
            assert p('BrakeStage')==2 and p('TrueVIN')==vin and vin in p('BrakeSlip'),p('BrakeSlip')
            assert (p('BrakeLeftN'),p('BrakeRightN'))==(3200,1250 if case else 3100)
            poses=wheels();drum_rot=drums[0].get_actor_rotation()
            key('Tab')
        elif stage==5:
            assert hud.get_editor_property('ClipboardOpen')
            slip=hud.get_editor_property('FiledBrakeSlip')
            assert slip.is_visible() and vin in str(slip.get_text())
            assert all(same(a,b,.1) for a,b in zip(poses,wheels())) and same(drums[0].get_actor_rotation(),drum_rot,.1)
            key('Tab')
        elif stage==6:
            if case==1:key('H')
            else:
                if case==0:
                    c.call_method('IssueBrakeHold',())
                    assert p('Phase')==1 and p('Money')==money
                c.call_method('Report',(False,))
        elif stage==7:
            good=case!=2
            assert p('Phase')==2 and p('LastGood')==good and p('Money')==money+(50 if good else -100),(p('Money'),money,p('Phase'),p('LastGood'),p('LastMessage'))
            if case==1:assert 'SAFETY HOLD' in str(p('LastMessage'))
            c.call_method('IssueBrakeHold',())
            assert p('Money')==money+(50 if good else -100)
            print('BRAKE_CASE_PASS',case,p('BrakeSlip'),p('LastMessage'))
            case+=1
            if case==3:
                print('BRAKE_PIE_PASS')
                stage=-2
            else:stage=-1
        stage+=1
        last=time.monotonic()
    except Exception:
        print('BRAKE_PIE_FAIL',case,stage,traceback.format_exc())
        stage=-1
cb=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()
