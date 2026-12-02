"""Zip the staged exe with the tester sheet and feedback form, ready to hand to playtesters.

Run after Scripts/PackageInspectionStation.ps1:

    python Scripts/MakePlaytestKit.py

Writes Saved/PlaytestKit/InspectionStation-Playtest-<build date>.zip holding one folder of the same name: the
game, Playtest/READ ME FIRST.txt and Playtest/FEEDBACK.txt. The .ucas/.utoc/.pak are already compressed, so they
are stored; the rest is deflated. Refuses to run while the build holds a Saved folder, which would hand testers
our logs, settings and saves. Read the logs they send back with Scripts/SummarizePlaytest.py.
"""
import datetime
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "Saved/StagedBuilds/Windows"
STORED = {".ucas", ".utoc", ".pak"}

assert (BUILD / "InspectionStation.exe").exists(), "no build: run Scripts/PackageInspectionStation.ps1 first"
leftovers = list(BUILD.glob("*/Saved"))
assert not leftovers, "delete the test run's Saved folder first (logs, settings, saves): %s" % leftovers
built = datetime.date.fromtimestamp((BUILD / "InspectionStation.exe").stat().st_mtime)
name = "InspectionStation-Playtest-%s" % built
kit = ROOT / "Saved/PlaytestKit" / (name + ".zip")
kit.parent.mkdir(parents=True, exist_ok=True)
partial = kit.with_suffix(".partial")

files = [(p, "%s/%s" % (name, p.relative_to(BUILD).as_posix())) for p in sorted(BUILD.rglob("*")) if p.is_file()]
files += [(ROOT / "Playtest" / sheet, "%s/%s" % (name, sheet)) for sheet in ("READ ME FIRST.txt", "FEEDBACK.txt")]
with zipfile.ZipFile(partial, "w", allowZip64=True) as z:
    for path, arcname in files:
        z.write(path, arcname, zipfile.ZIP_STORED if path.suffix in STORED else zipfile.ZIP_DEFLATED)
# Read every file back before calling the kit done: a broken zip would cost a tester their session.
with zipfile.ZipFile(partial) as z:
    bad = z.testzip()
    assert bad is None, "corrupt entry in the kit: %s" % bad
    assert sorted(z.namelist()) == sorted(a for _, a in files), "kit is missing files"
partial.replace(kit)
print("PLAYTEST_KIT %s  %d files  %.2f GB" % (kit, len(files), kit.stat().st_size / 1e9))
