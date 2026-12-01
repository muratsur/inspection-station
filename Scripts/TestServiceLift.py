import unreal as u
import time,traceback,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from underbody_checks import mesh_from_asset
from editor_toolset.toolsets.blueprint import BlueprintTools as B
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
carbp=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
liftbp=u.load_asset('/Game/InspectionStation/BP_BayLift')
for name in ['Phase','VariantIdx','CareerSlot','EvidenceNotice','LiftReleaseReady']:
    B.set_variable_instance_editable(carbp,name,True)
B.compile_blueprint(carbp,True)
u.get_default_object(carbp.generated_class()).set_editor_property('CareerSlot','LiftQA'+str(time.time_ns()))
actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
car=next(a for a in actors if a.get_actor_label()=='InspectableCar')
assert abs(car.get_actor_location().z)<0.1,car.get_actor_location()
for x in [374,526]:
    for y in [325,595]:
        start,end=u.Vector(x,y,2),u.Vector(x,y,-10)
        hit=u.SystemLibrary.line_trace_single(ed.get_editor_world(),start,end,u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[car],u.DrawDebugTrace.NONE,True)
        assert hit and abs(hit.to_tuple()[5].z)<.1,(x,y,hit)
tops={}
for a in actors:
    if a.get_actor_label().endswith(('lift_006','lift_007','lift_008','lift_009')):
        mesh=u.DynamicMesh()
        comp=a.static_mesh_component
        u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(comp.static_mesh,mesh,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
        spatial=u.GeometryScript_MeshSpatial
        bvh=spatial.build_bvh_for_mesh(mesh)[1]
        # The pads were trimmed back to their sill lines (Scripts/TrimLiftPads.py), so the raised
        # contact cap sits at each pad's inner end: sample it where it now is, mirrored 397/503.
        cx=397 if a.get_actor_label().endswith(('006','007')) else 503
        cy=433 if a.get_actor_label().endswith(('006','008')) else 488
        origin=comp.get_world_transform().inverse_transform_location(u.Vector(cx,cy,100))
        hit=spatial.find_nearest_ray_intersection_with_mesh(mesh,bvh,origin,u.Vector(0,0,-1),u.GeometryScriptSpatialQueryOptions())[1]
        top=comp.get_world_transform().transform_location(hit.hit_position).z
        print('PAD_TOP',a.get_actor_label(),top)
        assert abs(top-24.4)<0.1
        tops[a.get_actor_label()[-3:]]=(cx,cy,top)
# A pad standing under air lifts nothing, so each pad's own contact point is checked against the body
# above it: the shell has no collision to trace against, so its mesh is probed with a ray fired upward
# and the first surface it meets is the rocker's underside, what the pad actually presses on. The lift
# raises the carriage by `gap`, so that is the body-to-pad distance a correct lift leaves: a hair.
spatial=u.GeometryScript_MeshSpatial
shell=next(c for c in car.get_components_by_class(u.PoseableMeshComponent) if c.get_name()=='CarMesh')
xf=shell.get_world_transform()
for var,shell_name,travel in ((1,'SK_SUV01_Open',12.38),(2,'SK_SUV02_Open',2.92)):
    m=mesh_from_asset(u.load_asset('/Game/CitySampleVehicles/InspectionUnderbody/'+shell_name))[0]
    bvh=spatial.build_bvh_for_mesh(m)[1]
    for pad,(cx,cy,top) in sorted(tops.items()):
        at=xf.inverse_transform_location(u.Vector(cx,cy,0.0))
        hit=spatial.find_nearest_ray_intersection_with_mesh(m,bvh,u.Vector(at.x,at.y,at.z-2000.0),u.Vector(0,0,1),u.GeometryScriptSpatialQueryOptions())[1]
        p=hit.hit_position
        assert abs(p.x-at.x)<0.5 and abs(p.y-at.y)<0.5 and 0.0<p.z<200.0,('no shell over the pad',var,pad,p)
        under=xf.transform_location(p).z
        print('PAD_CONTACT variant=%d pad=%s x=%.0f y=%.0f underside=%.2f need=%.2f gap=%+.2f'%(var,pad,cx,cy,under,top+travel,under-top-travel))
        assert -0.5<under-top-travel<1.0,('pad does not meet the body',var,pad,round(under-top-travel,2))
u.EditorPythonScripting.set_keep_python_script_alive(True)
stage=0
start=stamp=time.monotonic()
def tick(dt):
    global stage,stamp
    try:
        if time.monotonic()-stamp<4:return
        if stage==-1:
            u.unregister_slate_post_tick_callback(cb)
            u.EditorPythonScripting.set_keep_python_script_alive(False)
            u.SystemLibrary.quit_editor()
            return
        assert time.monotonic()-start<120,'test timeout'
        w=ed.get_game_world()
        if not w:return
        c=u.GameplayStatics.get_actor_of_class(w,carbp.generated_class())
        lift=u.GameplayStatics.get_actor_of_class(w,liftbp.generated_class())
        arms=u.GameplayStatics.get_all_actors_with_tag(w,'LiftCarriage')
        assert len(arms)==10,len(arms)
        if stage in [1,2] and '-nullrhi' not in u.SystemLibrary.get_command_line().lower():
            review=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/'ServiceLift'
            shot='raised.png' if stage==1 else 'lowered.png'
            u.SystemLibrary.execute_console_command(w,'Shot filename='+str(review/shot).replace(chr(92),'/'))
        # The pit lights follow the lift: lit under a parked car they would show what hides there.
        lit=[l.is_visible() for l in lift.get_components_by_class(u.LocalLightComponent)]
        assert lit==[stage in [1,3]]*2,('pit lights',stage,lit)
        if stage==0:
            pawn=u.GameplayStatics.get_player_pawn(w,0)
            view=u.Vector(100,775,100)
            pawn.set_actor_location(view,False,True)
            pc=u.GameplayStatics.get_player_controller(w,0)
            pc.set_control_rotation(u.MathLibrary.find_look_at_rotation(view+u.Vector(0,0,62),u.Vector(450,460,125)))
            for widget_name in ['WBP_MainMenu','WBP_ShiftBrief']:
                cls=u.load_class(None,'/Game/InspectionStation/UI/'+widget_name+'.'+widget_name+'_C')
                for widget in u.WidgetLibrary.get_all_widgets_of_class(w,cls,False):widget.remove_from_parent()
            u.GameplayStatics.set_game_paused(w,False)
            c.set_actor_tick_enabled(False)
            c.set_editor_property('Phase',1)
            c.set_editor_property('VariantIdx',1)
            mesh=next(m for m in c.get_components_by_class(u.PoseableMeshComponent) if m.get_name()=='CarMesh')
            mesh.set_skinned_asset_and_update(u.load_asset('/Game/CitySampleVehicles/InspectionUnderbody/SK_SUV01_Open'))
            c.set_actor_location(u.Vector(450,460,0),False,True)
            lift.call_method('ToggleLift',())
        elif stage in [1,3]:
            gap=12.38 if stage==1 else 2.92
            print('LIFT_RAISED',stage,c.get_actor_location().z,[a.get_actor_location().z for a in arms])
            assert abs(c.get_actor_location().z-205)<.1
            assert all(abs(a.get_actor_location().z-205-gap)<.1 for a in arms)
            c.call_method('Report',(False,))
            assert c.get_editor_property('Phase')==1 and not c.get_editor_property('LiftReleaseReady')
            assert 'Lower the service lift' in c.get_editor_property('EvidenceNotice')
            lift.call_method('ToggleLift',())
        elif stage in [2,4,5]:
            print('LIFT_DOWN',stage,c.get_actor_location().z,[a.get_actor_location().z for a in arms])
            assert abs(c.get_actor_location().z)<.1 and all(abs(a.get_actor_location().z)<.1 for a in arms)
            if stage==2:
                c.call_method('CheckLiftRelease',())
                assert c.get_editor_property('LiftReleaseReady')
                c.set_editor_property('VariantIdx',2)
            if stage==4:c.set_actor_location(u.Vector(150,460,0),False,True)
            if stage==5:
                print('SERVICE_LIFT_PIE_PASS')
                level.editor_request_end_play()
                stage=-2
            else:lift.call_method('ToggleLift',())
        stage+=1
        stamp=time.monotonic()
    except Exception:
        print('SERVICE_LIFT_PIE_FAIL',traceback.format_exc())
        level.editor_request_end_play()
        stage=-1
        stamp=time.monotonic()
cb=u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()






