"""PIE-only observation harness for the Core Reliability gate.

Run this file from Unreal's Python console, then start PIE. It never moves,
spawns, hides, or destroys gameplay actors; it only observes the one actor tagged
AuthoritativeCar and reports duplicate ownership, teleporting, flipping, and
completed outside->parked->outside cycles.
"""

import math
import unreal


TAG = unreal.Name("AuthoritativeCar")
TARGET_CYCLES = 10
MAX_STEP_CM = 175.0
MAX_ROLL_DEG = 12.0
PARKED_Y_MAX = 700.0
OUTSIDE_Y_MIN = 1000.0


state = {
    "world": None,
    "actor_name": None,
    "last_location": None,
    "saw_parked": False,
    "cycles": 0,
    "failures": 0,
}


def fail(message):
    state["failures"] += 1
    unreal.log_error(f"CORE_GATE FAIL {message}")


def tick(_delta_seconds):
    # get_pie_worlds already returns only active Play-In-Editor worlds.  UE 5.8
    # does not expose World.get_world_type() to Python, so filtering by that
    # method breaks the observer on every frame.
    worlds = [
        world
        for world in unreal.EditorLevelLibrary.get_pie_worlds(False)
        if world
    ]
    if not worlds:
        return

    world = worlds[0]
    if state["world"] != world.get_name():
        state.update(
            world=world.get_name(),
            actor_name=None,
            last_location=None,
            saw_parked=False,
            cycles=0,
            failures=0,
        )
        unreal.log(f"CORE_GATE START target_cycles={TARGET_CYCLES}")

    cars = unreal.GameplayStatics.get_all_actors_with_tag(world, TAG)
    if len(cars) != 1:
        fail(f"authoritative_car_count={len(cars)} expected=1")
        return

    car = cars[0]
    name = car.get_name()
    if state["actor_name"] is None:
        state["actor_name"] = name
    elif state["actor_name"] != name:
        fail(f"actor_swap old={state['actor_name']} new={name}")
        state["actor_name"] = name

    location = car.get_actor_location()
    rotation = car.get_actor_rotation()
    previous = state["last_location"]
    if previous is not None:
        step = math.sqrt(
            (location.x - previous.x) ** 2
            + (location.y - previous.y) ** 2
            + (location.z - previous.z) ** 2
        )
        if step > MAX_STEP_CM:
            fail(f"teleport step_cm={step:.1f} location={location}")
    state["last_location"] = unreal.Vector(location.x, location.y, location.z)

    if abs(rotation.roll) > MAX_ROLL_DEG:
        fail(f"flip roll={rotation.roll:.1f} actor={name}")

    if location.y <= PARKED_Y_MAX:
        state["saw_parked"] = True
    elif state["saw_parked"] and location.y >= OUTSIDE_Y_MIN:
        state["cycles"] += 1
        state["saw_parked"] = False
        unreal.log(
            f"CORE_GATE CYCLE {state['cycles']}/{TARGET_CYCLES} "
            f"failures={state['failures']} actor={name}"
        )
        if state["cycles"] >= TARGET_CYCLES:
            result = "PASS" if state["failures"] == 0 else "FAIL"
            unreal.log(
                f"CORE_GATE {result} cycles={state['cycles']} "
                f"failures={state['failures']}"
            )


try:
    unreal.unregister_slate_post_tick_callback(_core_gate_handle)
except Exception:
    pass

_core_gate_handle = unreal.register_slate_post_tick_callback(tick)
unreal.log("CORE_GATE MONITOR_READY start PIE to begin observation")
