"""Run in an isolated Unreal editor with -ExecutePythonScript. No fixture assets are saved."""
import time
import traceback
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

car_bp = u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
for field in ('CareerSlot', 'Phase', 'CareerShopOpen', 'GameOver', 'ShiftEnded', 'HasContraband', 'AnomalyType'):
    B.set_variable_instance_editable(car_bp, field, True)
B.compile_blueprint(car_bp, True)
u.get_default_object(car_bp.generated_class()).set_editor_property('CareerSlot', 'PerformanceTest_' + str(time.time_ns()))
level = u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
u.EditorPythonScripting.set_keep_python_script_alive(True)
start = time.monotonic()
stage = 0
ending = None

def expect_clip(driver, expected):
    clip = u.load_asset('/Game/InspectionStation/Driver/Performance/A_Driver' + expected)
    position = driver.get_position()
    assert 0 <= position <= clip.get_play_length()
    sample = clip.get_anim_pose_at_frame(round(position * 30), u.AnimPoseEvaluationOptions())
    actual = driver.get_socket_transform('Head', u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE).rotation
    reference = sample.get_bone_pose('Head').rotation
    dot = abs(sum(getattr(actual, k) * getattr(reference, k) for k in 'xyzw'))
    assert dot > .9999, (expected, position, actual, reference, driver.is_visible(),
                         driver.get_owner().get_editor_property('DriverVisualReady'),
                         driver.get_owner().get_editor_property('DriverVisualState'))
    owner = driver.get_owner()
    assert owner.get_editor_property('DriverVisualState') == int(expected != 'Idle')
    assert driver.is_visible()
    print('PERFORMANCE_CLIP ' + expected)

def tick(dt):
    global stage, ending, began
    try:
        if ending is not None:
            if time.monotonic() - ending > 2:
                u.unregister_slate_post_tick_callback(callback)
                u.EditorPythonScripting.set_keep_python_script_alive(False)
                u.SystemLibrary.quit_editor()
            return
        assert time.monotonic() - start < 150, f'Timeout at stage {stage}'
        world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
        if not world:
            return
        cars = u.GameplayStatics.get_all_actors_with_tag(world, 'AuthoritativeCar')
        if not cars:
            return
        car = cars[0]
        driver = car.get_component_by_class(u.SkeletalMeshComponent)
        now = u.GameplayStatics.get_time_seconds(world)
        if stage == 0 and time.monotonic() - start > 5:
            for name in ('WBP_MainMenu', 'WBP_ShiftBrief'):
                cls = u.load_class(None, f'/Game/InspectionStation/UI/{name}.{name}_C')
                for widget in u.WidgetLibrary.get_all_widgets_of_class(world, cls, False):
                    widget.remove_from_parent()
            driver.set_editor_property('visibility_based_anim_tick_option', u.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
            u.GameplayStatics.set_game_paused(world, False)
            print('PERFORMANCE_ARRIVAL', car.is_actor_tick_enabled(), car.get_editor_property('Phase'), driver.is_visible())
            for field, value in {'GameOver':False, 'CareerShopOpen':False, 'ShiftEnded':False, 'HasContraband':True, 'AnomalyType':4}.items():
                car.set_editor_property(field, value)
            stage = -1
        elif stage == -1 and car.get_editor_property('Phase') == 1:
            pawn = u.GameplayStatics.get_player_pawn(world, 0)
            pawn.set_actor_location(car.get_actor_location() + u.Vector(0,-260,100), False, False)
            controller = u.GameplayStatics.get_player_controller(world, 0)
            controller.set_control_rotation(u.MathLibrary.find_look_at_rotation(pawn.get_actor_location(), car.get_actor_location() + u.Vector(0,0,90)))
            print('PERFORMANCE_START', car.is_actor_tick_enabled(), driver.get_name(), driver.is_visible())
            stage = 1
            began = now
        elif stage == 1 and now - began > 1.0:
            print('PERFORMANCE_IDLE_SAMPLE', car.get_editor_property('DriverVisualReady'), car.is_actor_tick_enabled(), driver.is_visible(), driver.get_position())
            expect_clip(driver, 'Idle')
            car.call_method('AskDriver', (2, False, False, False))
            stage = 2
            began = now
        elif stage == 2 and now - began > .15:
            expect_clip(driver, 'Answer')
            stage = 3
        elif stage == 3 and now - began > 2.4:
            expect_clip(driver, 'Idle')
            car.call_method('AskDriver', (3, False, True, False))
            stage = 4
            began = now
        elif stage == 4 and now - began > .15:
            expect_clip(driver, 'Followup')
            stage = 5
        elif stage == 5 and now - began > 2.4:
            expect_clip(driver, 'Idle')
            car.call_method('ResetCar', ())
            stage = 6
            began = now
        elif stage == 6 and now - began > .25:
            expect_clip(driver, 'Idle')
            print('DRIVER_PERFORMANCE_SUITE_PASS')
            level.editor_request_end_play()
            ending = time.monotonic()
    except Exception:
        print('DRIVER_PERFORMANCE_SUITE_FAIL ' + traceback.format_exc())
        level.editor_request_end_play()
        ending = time.monotonic()

callback = u.register_slate_post_tick_callback(tick)
level.editor_request_begin_play()
