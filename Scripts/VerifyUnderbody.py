"""Run both underbody checks and print one verdict.

BuildCarUnderbody.py calls the same verify() at the end of every rebuild, so this entry is that
pass run by hand: shell clipping on both variants plus the part-to-part overlap audit against
underbody_overlap_baseline.txt. Exit markers are UB_VERIFY_PASS / UB_VERIFY_FAIL.
"""
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())) / "Scripts"))
from underbody_checks import verify

verify()
u.SystemLibrary.quit_editor()
