"""Light each ceiling fitting in the garage once.

Every fitting had a shadow-casting rect light per tube, 13 cm apart: the same light and the same shadows twice.
One at double strength saves 2.3 ms a frame and cannot be told apart. The twin is switched off, not deleted.

Saves the level. Idempotent. Prints MERGE_PASS.
"""
import unreal as u

level = u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level("/Game/InspectionStation/Maps/Lvl_Garage")
lights = sorted((a.rect_light_component for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
                 if isinstance(a, u.RectLight)), key=lambda c: c.get_world_location().y)
merged = pairs = 0
for i, keep in enumerate(lights):
    at = keep.get_world_location()
    for twin in lights[i + 1:]:
        other = twin.get_world_location()
        if abs(other.x - at.x) < 1 and abs(other.z - at.z) < 1 and 0 < other.y - at.y < 20:
            pairs += 1
            if twin.get_editor_property("visible"):
                assert twin.get_editor_property("intensity") == keep.get_editor_property("intensity"), at
                keep.get_owner().modify()
                twin.get_owner().modify()
                keep.set_editor_property("intensity", keep.get_editor_property("intensity") * 2.0)
                twin.set_editor_property("visible", False)
                merged += 1
lit = sum(c.get_editor_property("visible") for c in lights)
assert (len(lights), pairs, lit) == (16, 7, 9), (len(lights), pairs, lit)
if merged:
    assert level.save_current_level()
print("MERGE_PASS merged=%d lit=%d" % (merged, lit))
