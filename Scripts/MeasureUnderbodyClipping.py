"""Measure whether underbody parts are clipped into the car shell (shell half only).

The measurement lives in underbody_checks.py; VerifyUnderbody.py runs it together with the
part-overlap audit, which is the check a rebuild has to pass.
"""
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from underbody_checks import car_actor, ensure_garage_level, shell_clipping

ensure_garage_level()
shell_clipping(car_actor())
u.log("UB_CLIP DONE")
u.SystemLibrary.quit_editor()
