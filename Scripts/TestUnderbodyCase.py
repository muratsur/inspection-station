"""Exercise both exhaust cases, including real captures, driver follow-up and verdicts."""
import time
import traceback
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
review=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/'Underbody/Review'
review.mkdir(parents=True,exist_ok=True)
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
carbp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
hudbp=u.load_asset('/Game/InspectionStation/UI/WBP_HUD')
for f in ['CareerSlot','VariantIdx','LaneX','HasContraband','AnomalyType','UnderbodyCase','Phase','CareerShopOpen','GameOver','ShiftEnded','EvidencePhoto','EvidenceReason','EvidenceTexture','BracketPhoto','DriverReply','DriverChallenged','Day','OrderDigit','LastGood']:
    B.set_variable_instance_editable(carbp,f,True)
B.compile_blueprint(carbp,True)
u.get_default_object(carbp.generated_class()).set_editor_property('CareerSlot','ExhaustQA'+str(time.time_ns()))
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
u.EditorPythonScripting.set_keep_python_script_alive(True)
stage=0
bad=False
start=stamp=time.monotonic()
def tick(dt):
    global stage,stamp,bad
    if time.monotonic()-stamp<3:return
    try:
        if stage==-1:
            u.unregister_slate_post_tick_callback(cb)
            u.EditorPythonScripting.set_keep_python_script_alive(False)
            u.SystemLibrary.quit_editor()
            return
        assert time.monotonic()-start<220,stage
        w=ed.get_game_world()
        if not w:return
        c=u.GameplayStatics.get_actor_of_class(w,carbp.generated_class())
        hud=u.WidgetLibrary.get_all_widgets_of_class(w,hudbp.generated_class(),False)[0]
        pc=u.GameplayStatics.get_player_controller(w,0)
        pawn=u.GameplayStatics.get_player_pawn(w,0)
        p=c.get_editor_property
        setp=c.set_editor_property
        parts={comp.get_name():comp for comp in c.get_components_by_class(u.SceneComponent)}
        key=lambda k:u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',(k,))
        ask=lambda n:c.call_method('AskDriver',(n,False,False,False))
        if stage==0:
            for name in ['WBP_MainMenu','WBP_ShiftBrief']:
                cls=u.load_class(None,'/Game/InspectionStation/UI/'+name+'.'+name+'_C')
                for widget in u.WidgetLibrary.get_all_widgets_of_class(w,cls,False):widget.remove_from_parent()
            u.GameplayStatics.set_game_paused(w,False)
            u.WidgetLibrary.set_input_mode_game_only(pc)
            u.WidgetLibrary.set_focus_to_game_viewport()
            # Exercise the real reset/selection path until the requested customer arrives.
            for repeat in range(350):
                c.call_method('ResetCar',())
                if p('LaneX')==450 and p('VariantIdx')==2 and p('AnomalyType')==int(bad):break
            else:raise AssertionError('customer never generated')
            assert p('BracketPhoto')==0
            for n,v in [('Phase',1),('CareerShopOpen',False),('GameOver',False),('ShiftEnded',False),('Day',1),('OrderDigit',0)]:setp(n,v)
            c.set_actor_location(u.Vector(450,460,0),False,True)
            pawn.set_actor_location(u.Vector(505,615,98),False,True)
        elif stage==1:
            assert p('UnderbodyCase') and parts['ExhaustRepair'].is_visible()
            assert parts['WrappedPacket'].is_visible()==bad and not parts['BoxMesh'].is_visible()
            # The case is only believable on the real exhaust; it once sat at the car's centre unnoticed.
            assert parts['RealUnderbody'].static_mesh.get_name()=='SM_Underbody_SUV02',parts['RealUnderbody'].static_mesh
            assert c.get_component_by_class(u.PoseableMeshComponent).get_skinned_asset().get_name()=='SK_SUV02_Open'
            muffler=parts['CarMesh'].get_world_transform().transform_location(u.Vector(-78,25,28))
            off=(parts['WrappedPacket'].get_world_location()-muffler).length()
            assert off<40,('case is off the exhaust',off)
            driver=c.get_component_by_class(u.SkeletalMeshComponent)
            assert driver.is_bone_hidden_by_name('LeftFoot') and driver.is_bone_hidden_by_name('RightFoot'),'feet through the floor'
            ask(2)
            assert 'welded' in p('DriverReply'),p('DriverReply')
            ask(3)
            assert not p('DriverChallenged')
            key('G')
        elif stage==2:
            assert c.get_actor_location().z>200
            aim=parts['ExhaustRepair'].get_world_location()+u.Vector(0,0,-11)
            pawn.set_actor_location(u.Vector(aim.x+26,aim.y+36,98),False,True)
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(pawn.get_actor_location()+u.Vector(0,0,62),aim))
        elif stage==3:
            u.SystemLibrary.execute_console_command(w,'Shot filename='+str(review/('parcel.png' if bad else 'repair.png')).replace(chr(92),'/'))
            key('C')
        elif stage==4:
            index=p('BracketPhoto')
            assert index>0,(hud.get_editor_property('PhotoCount'),p('BracketPhoto'))
            key('Tab')
        elif stage==4.25:
            key('Q')
        elif stage==4.5:
            key('V')
        elif stage==4.75:
            assert p('EvidencePhoto')==p('BracketPhoto') and p('EvidenceTexture')
            key('Tab')
            ask(3)
            assert p('DriverChallenged') and ('parcel' if bad else 'pipe') in p('DriverReply'),p('DriverReply')
            key('G')
        elif stage==5:
            assert c.get_actor_location().z<1
            c.call_method('Report',(bad,))
            assert p('LastGood') and p('Phase')==2,(bad,p('LastGood'),p('Phase'))
            print('EXHAUST_CASE_PASS',bad)
            if bad:
                print('EXHAUST_SUITE_PASS')
                level.editor_request_end_play()
                stage=-2
            else:
                bad=True
                stage=-1
        stage+=0.25 if 4<=stage<5 else 1
        stamp=time.monotonic()
    except Exception:
        print('EXHAUST_SUITE_FAIL',stage,traceback.format_exc())
        level.editor_request_end_play()
        stage=-1
        stamp=time.monotonic()
cb=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()

