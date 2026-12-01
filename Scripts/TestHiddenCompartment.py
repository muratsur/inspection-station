"""Exercise the hidden compartment with real PIE keyboard input in a disposable editor."""
import time
import traceback
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

root=Path(__file__).resolve().parents[1]
review=root/'Saved/Compartment/Review'
review.mkdir(exist_ok=True)
carbp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
hudbp=u.load_asset('/Game/InspectionStation/UI/WBP_HUD')
for name in ['CareerSlot','Phase','CareerShopOpen','ShiftEnded','GameOver','VariantIdx','HasContraband','AnomalyType','OpenRD','AlphaRD','MirrorOut','LinerRaised','DriverReply','AskedCargo','EvidencePhoto','DriverChallenged','DriverNotes']:
    B.set_variable_instance_editable(carbp,name,True)
B.compile_blueprint(carbp,True)
u.get_default_object(carbp.generated_class()).set_editor_property('CareerSlot','CompartmentTest_'+str(time.time_ns()))
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
u.EditorPythonScripting.set_keep_python_script_alive(True)
stage=0
stamp=begin=time.monotonic()
ended=False
def tick(dt):
    global stage,stamp,ended
    try:
        elapsed=time.monotonic()-stamp
        if ended:
            if elapsed>3:
                u.unregister_slate_post_tick_callback(callback)
                u.EditorPythonScripting.set_keep_python_script_alive(False)
                u.SystemLibrary.quit_editor()
            return
        if time.monotonic()-begin>180: raise RuntimeError('timeout at stage '+str(stage))
        if elapsed<2:return
        w=ed.get_game_world()
        if not w:return
        cars=u.GameplayStatics.get_all_actors_with_tag(w,'AuthoritativeCar')
        widgets=u.WidgetLibrary.get_all_widgets_of_class(w,hudbp.generated_class(),False)
        if not cars or not widgets:return
        c=cars[0]
        h=widgets[0]
        p=c.get_editor_property
        setp=c.set_editor_property
        parts={o.get_name():o for o in c.get_components_by_class(u.SceneComponent)}
        well=parts['CargoWell']
        pc=u.GameplayStatics.get_player_controller(w,0)
        pawn=u.GameplayStatics.get_player_pawn(w,0)
        key=lambda k:u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',(k,))
        ask=lambda topic,exam:c.call_method('AskDriver',(topic,False,False,exam))
        def shot(name):
            u.SystemLibrary.execute_console_command(w,'Shot showui filename='+str(review/(name+'.png')).replace(chr(92),'/'))
        def start_case(bad):
            for n,v in [('Phase',1),('GameOver',False),('ShiftEnded',False),('CareerShopOpen',False),('HasContraband',bad),('AnomalyType',1 if bad else 0),('OpenRD',True)]:setp(n,v)
            c.call_method('ResetCargoWell',())
            c.call_method('FitCargoWell',())
            aim=well.get_world_location()
            pos=aim-parts['CarMesh'].get_forward_vector()*110
            pos.z=c.get_actor_location().z+94
            pawn.set_actor_location(pos,False,True)
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(pos+u.Vector(0,0,62),aim))
        if stage==0:
            if time.monotonic()-begin<10:return
            for name in ['WBP_MainMenu','WBP_ShiftBrief']:
                cls=u.load_class(None,'/Game/InspectionStation/UI/'+name+'.'+name+'_C')
                for menu in u.WidgetLibrary.get_all_widgets_of_class(w,cls,False):menu.remove_from_parent()
            u.GameplayStatics.set_game_paused(w,False)
            u.WidgetLibrary.set_input_mode_game_only(pc)
            u.WidgetLibrary.set_focus_to_game_viewport()
            for _ in range(40):
                if p('VariantIdx')==1:break
                c.call_method('ResetCar',())
            assert p('VariantIdx')==1
            c.set_actor_location(u.Vector(450,460,c.get_actor_location().z),False,True)
            start_case(True)
        elif stage in (1,6):
            assert well.is_visible()
            assert not p('LinerRaised') and not p('MirrorOut')
            ask(1,False)
            assert 'empty' in p('DriverReply'),p('DriverReply')
            ask(3,True)
            assert not p('DriverChallenged'),p('DriverReply')
            assert parts['WellParcel'].is_visible()==(stage==1)
            assert parts['RepairStrap'].is_visible()==(stage==6)
            key('M')
        elif stage in (2,7):
            assert p('MirrorOut') and parts['MirrorGlass'].is_visible(), (stage,p('Phase'),p('OpenRD'),pawn.get_actor_location(),well.get_world_location())
            shot('mirror_'+str(stage))
            stage+=0.5
            stamp=time.monotonic()
            return
        elif stage in (2.5,7.5):
            key('X')
            stage-=0.5
        elif stage in (3,8):
            assert p('LinerRaised') and not p('MirrorOut')
            assert abs(parts['LinerHinge'].get_relative_transform().rotation.rotator().pitch)>60
            shot('parcel' if stage==3 else 'repair')
            stage+=0.5
            stamp=time.monotonic()
            return
        elif stage in (3.5,8.5):
            key('C')
            stage-=0.5
        elif stage in (4,9):
            ask(3,True)
            assert p('DriverChallenged') and ('parcel' if stage==4 else 'strap') in p('DriverReply'),p('DriverReply')
            u.log('COMPARTMENT_CASE_PASS '+str(stage))
        elif stage==5:
            c.call_method('ResetDriverInterview',())
            start_case(False)
        elif stage==10:
            c.call_method('ResetCar',())
            assert not p('LinerRaised') and not p('MirrorOut')
            u.log('COMPARTMENT_SUITE_PASS')
            level.editor_request_end_play()
            ended=True
        stage+=1
        stamp=time.monotonic()
    except Exception:
        u.log_error('COMPARTMENT_SUITE_FAIL '+traceback.format_exc())
        level.editor_request_end_play()
        ended=True
        stamp=time.monotonic()
callback=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()




