"""Play the brake-to-lift route and measure three physical tread positions."""
import sys,time,traceback
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tread_geometry import measured
tread={v:measured(v) for v in (1,2)}
print('TREAD_MEASURED',tread)
LCD={1:'bc',5:'acdfg',6:'acdefg'}  # the segments of the gauge's first digit

carbp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
hudbp=u.load_asset('/Game/InspectionStation/UI/WBP_HUD')
for bp,fields in [(carbp,'CareerSlot TreadRoute TreadWorn TreadEquipped TreadZone TreadOuter TreadCenter TreadInner TreadFiled TreadFailed TreadSlip LiftReleaseReady EvidenceNotice BrakeWeakRight BrakeStage BrakeSlip LaneX Phase VariantIdx TrueVIN BnFRWheel GameOver ShiftEnded CareerShopOpen AnomalyType OrderDigit Day Money LastGood LastMessage'),(hudbp,'ClipboardOpen GaugeShown')]:
    for n in fields.split():B.set_variable_instance_editable(bp,n,True)
    B.compile_blueprint(bp,True)
u.get_default_object(carbp.generated_class()).set_editor_property('CareerSlot','TreadTest'+str(time.time_ns()))
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
review=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/'TreadGauge/Review'
review.mkdir(parents=True,exist_ok=True)
u.EditorPythonScripting.set_keep_python_script_alive(True)
case=step=sample=0
flashed=0.0
last=started=time.monotonic()
def tick(dt):
    global case,step,sample,last,vin,brakes,money,hub,aim,flashed
    if time.monotonic()-last<.6:return
    try:
        if step==-1:
            level.editor_request_end_play();step=-2;last=time.monotonic();return
        if step==-2:
            if ed.get_game_world() or time.monotonic()-last<3:return
            u.unregister_slate_post_tick_callback(cb);u.EditorPythonScripting.set_keep_python_script_alive(False);u.SystemLibrary.quit_editor();return
        assert time.monotonic()-started<360,(case,step)
        w=ed.get_game_world()
        if not w:return
        c=u.GameplayStatics.get_actor_of_class(w,carbp.generated_class())
        h=u.WidgetLibrary.get_all_widgets_of_class(w,hudbp.generated_class(),False)[0]
        pawn=u.GameplayStatics.get_player_pawn(w,0);pc=u.GameplayStatics.get_player_controller(w,0)
        p=c.get_editor_property
        key=lambda k:u.get_default_object(u.SlateInspectorToolset).call_method('PressKey',(k,))
        def waitfor(condition,limit=40):
            assert condition or time.monotonic()-last<limit,(step,c.get_actor_location(),p('Phase'),p('TreadRoute'),p('TreadZone'))
            return not condition
        def band():
            return {part.get_name():part for part in c.get_components_by_class(u.StaticMeshComponent)}['WornInnerShoulder']
        def socket_loc():
            return p('CarMesh').get_socket_location(p('BnFRWheel'))
        def prompt_shown():
            prompt=h.get_editor_property('TreadPrompt')
            return None if waitfor(prompt.is_visible(),5) else str(prompt.get_text())
        def prompt_hidden():
            return waitfor(not h.get_editor_property('TreadPrompt').is_visible(),5)
        def shot(name):
            u.SystemLibrary.execute_console_command(w,'Shot showui filename='+str(review/name).replace(chr(92),'/'))
        def probe_aim(hub):
            # Three places on the tread as it is modelled: outer, middle and inner.
            inner,outer,radius=tread[p('VariantIdx')]
            return hub+u.Vector([outer-3,(inner+outer)/2,inner+3][sample],0,-radius)
        if step==0:
            if case==0:
                for n in ['WBP_MainMenu','WBP_ShiftBrief']:
                    cls=u.load_class(None,'/Game/InspectionStation/UI/'+n+'.'+n+'_C')
                    for v in u.WidgetLibrary.get_all_widgets_of_class(w,cls,False):v.remove_from_parent()
                u.GameplayStatics.set_game_paused(w,False);u.WidgetLibrary.set_input_mode_game_only(pc);u.WidgetLibrary.set_focus_to_game_viewport()
            for i in range(800):
                c.call_method('ResetCar',())
                # A worn tyre on each SUV (cases 0 and 2), and a sound one.
                if p('LaneX')==(150 if case==0 else 450) and p('AnomalyType')==0 and p('VariantIdx')==[1,2,2][case]:break
            else:raise AssertionError('fixture unavailable')
            for n,v in [('TreadWorn',case!=1),('BrakeWeakRight',False),('CareerShopOpen',False),('GameOver',False),('ShiftEnded',False),('OrderDigit',0),('Day',2)]:c.set_editor_property(n,v)
            assert not p('TreadFiled') and not p('TreadSlip') and not p('TreadEquipped')
            pawn.set_actor_location(u.Vector(p('LaneX')-180,420,98),False,True);sample=0
        elif step==1:
            if waitfor(p('Phase')==1):return
            money=p('Money');vin=p('TrueVIN')
            if case==0:key('Y')
            else:step=4
        elif step==2:
            if waitfor(p('BrakeStage')==2):return
            brakes=p('BrakeSlip');assert 'PASS' in brakes;key('L')
        elif step==3:
            assert p('TreadRoute')>0
            if waitfor(not band().is_visible(),5):return
            text=prompt_shown()
            if text is None:return
            assert 'Moving to the service lift' in text,(case,step,text)
            c.call_method('Report',(False,));assert p('Money')==money and p('Phase')==1
        elif step==4:
            if waitfor(p('TreadRoute')==0,75):return
            assert p('TrueVIN')==vin and p('BrakeSlip')==brakes
        elif step==5:
            assert p('LaneX')==450
            c.call_method('MeasureTread',());assert not p('TreadSlip')
            pawn.set_actor_location(u.Vector(505,615,98),False,True)
            text=prompt_shown()
            if text is None:return
            assert 'Raise lift' in text,(case,step,text)
            key('G')
        elif step==6:
            if waitfor(c.get_actor_location().z>199):return
            key('M')
        elif step==7:
            assert p('TreadEquipped') and h.get_editor_property('GaugeShown')
            text=prompt_shown()
            if text is None:return
            assert 'Probe' in text or 'Aim up' in text,(case,step,text)
            worn=band()
            assert worn.static_mesh and worn.is_visible()==(case!=1)
            hub=socket_loc()
            if case!=1:
                inner,outer,radius=tread[p('VariantIdx')]
                scl=worn.get_world_scale();loc=worn.get_world_location();off=loc.x-hub.x;size=worn.static_mesh.get_bounds().box_extent.x*scl.x
                print('TREAD_BAND',p('VariantIdx'),'out',off,'radius',size,'tyre',tread[p('VariantIdx')])
                assert inner<off-2 and off+2<(inner+outer)/2,('the worn band is not on the inner shoulder',off,inner,outer)
                assert abs(loc.y-hub.y)<1 and abs(loc.z-hub.z)<1 and abs(scl.x-scl.y)<.001,(loc,hub,scl)
                assert radius<size<radius+.5,('the worn band is inside the tyre or stands off it',size,radius)
            pawn.set_actor_location(u.Vector(hub.x,hub.y-72,98),False,True)
        elif step==8:
            aim=probe_aim(hub)
            eye=u.GameplayStatics.get_player_camera_manager(w,0).get_camera_location()
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(eye,aim))
        elif step==9:
            if p('TreadZone')!=sample+1:
                cam=u.GameplayStatics.get_player_camera_manager(w,0)
                eye=cam.get_camera_location()
                direction=u.MathLibrary.get_forward_vector(cam.get_camera_rotation())
                actualhub=socket_loc()
                aim=probe_aim(actualhub)
                assert time.monotonic()-last<6,(sample,p('TreadEquipped'),p('TreadZone'),eye,direction,aim,actualhub,pawn.get_actor_location())
                pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(eye,aim))
                return
            key('N')
        elif step==10:
            want=[6,5,(5 if case==1 else 1)][sample]
            assert p(['TreadOuter','TreadCenter','TreadInner'][sample])==want,p('TreadSlip')
            # and the gauge in the hand shows it
            parts={x.get_name():x for x in pawn.get_components_by_class(u.StaticMeshComponent)}
            lit=''.join(k for k in 'abcdefg' if parts['GaugeSeg'+k.upper()].is_visible())
            assert lit==LCD[want],('gauge display',want,lit)
            assert parts['GaugeDigits'].is_visible(),'the .00 is out'
            # Every measurement blinks the display, so a reading the same as the last still shows it was taken.
            blink=h.get_editor_property('GaugeFlashUntil')
            assert blink>flashed,('the display did not blink',blink,flashed)
            flashed=blink
            if sample<2:
                assert not p('TreadFiled')
                sample+=1;step=7
            else:
                assert p('TreadFiled') and p('TreadFailed')==(case!=1)
                shot(['inner-shoulder.png','inner-shoulder-clean.png','inner-shoulder-suv02.png'][case])
                c.call_method('HoldForTread',());assert p('Phase')==1 and p('Money')==money
                step=10.5;last=time.monotonic();return
        elif step==10.5:
            key('Tab');step=10
        elif step==11:
            if waitfor(h.get_editor_property('TreadPaper').is_visible(),5):return
            front=str(h.get_editor_property('TreadPaperFront').get_text())
            assert vin in front and ('PASS' if case==1 else 'FAIL') in front,(case,front)
            if prompt_hidden():return
            if case==0:
                assert brakes in str(h.get_editor_property('TreadPaperBrakes').get_text())
                shot('case-file.png')
            step=11.5;last=time.monotonic();return
        elif step==11.5:
            key('Tab');step=11
        elif step==12:
            pawn.set_actor_location(u.Vector(505,615,98),False,True);key('G')
        elif step==13:
            if waitfor(c.get_actor_location().z<.1):return
            c.call_method('CheckLiftRelease',())
            if waitfor(p('LiftReleaseReady')):return
            text=prompt_shown()
            if text is None:return
            assert ('Safety hold' in text) if p('TreadFailed') else ('complete' in text),(case,step,text)
            if case==0:key('H')
            else:c.call_method('Report',(False,))
        elif step==14:
            if waitfor(not band().is_visible(),5):return
            payout=money+(50 if case!=2 else -100)
            assert p('Phase')==2 and p('LastGood')==(case!=2) and p('Money')==payout,(p('Phase'),p('LastMessage'),p('Money'),p('EvidenceNotice'),p('TreadFailed'),h.get_editor_property('ClipboardOpen'))
            if case==0:assert 'SAFETY HOLD' in str(p('LastMessage')) and 'Inner 1' in str(p('LastMessage'))
            c.call_method('HoldForTread',());assert p('Money')==payout
            print('TREAD_CASE_PASS',case,vin,p('LastMessage'))
            case+=1
            if case==3:
                print('TREAD_PIE_PASS');step=-2
            else:step=-1
        step+=1;last=time.monotonic()
    except Exception:
        print('TREAD_PIE_FAIL',case,step,traceback.format_exc());step=-1;last=time.monotonic()
cb=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()
