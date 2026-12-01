"""Check underbody parts against each other for interpenetration (overlap half only).

The shell test only compares parts with the car body, so it cannot see two chassis parts passing
through one another: every part is a 100 cm prototyping cube or cylinder scaled and rotated by its
component transform, so both shapes are tested analytically in their own local space and only the
volume where two parts' world AABBs meet is sampled.

The measurement lives in underbody_checks.py; VerifyUnderbody.py runs it together with the shell
check and compares the pair list with underbody_overlap_baseline.txt.
"""
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from underbody_checks import car_actor, ensure_garage_level, part_overlaps

ensure_garage_level()
part_overlaps(car_actor())
u.log("UB_XING DONE")
u.SystemLibrary.quit_editor()
