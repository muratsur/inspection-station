"""Summarize the logs playtesters send back.

Each tester returns a zip holding their game's InspectionStation\\Saved folder and FEEDBACK.txt (see
Playtest/READ ME FIRST.txt). Unzip each tester into a folder of their own, then run:

    python Scripts/SummarizePlaytest.py <tester folder> [<tester folder> ...]

Every InspectionStation*.log under a folder is one launch of the game. Prints one block per tester, then the
targets from PRODUCTION-ROADMAP.md section 11 across all testers. It reads only what the Development build
already logs: the DIAG and VERDICT lines BP_InspectableCar.Report prints for every decision, Unreal's hardware
line, and whether the log closed normally. Understanding and the "felt clever" moment come from FEEDBACK.txt.

    python Scripts/SummarizePlaytest.py --self-test
"""
import re
import statistics
import sys
import tempfile
from datetime import datetime
from pathlib import Path

LINE = re.compile(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d):(\d{3})\]\[\s*\d+\](.*)$")
# AnomalyType numbers, as the driver interviews and the clipboard's reasons use them.
ANOMALY = {0: "clean", 1: "contraband", 2: "VIN mismatch", 3: "stolen wheel", 4: "paint mismatch"}


def read_launch(text):
    """One log file: when it ran, the hardware, every decision, and how it ended."""
    launch = {"start": None, "end": None, "hardware": "", "memory": "", "closed": False, "fatal": False,
              "verdicts": []}
    diag = {}
    for raw in text.splitlines():
        if "Log file closed" in raw:
            launch["closed"] = True
        found = LINE.match(raw)
        body, when = raw, None  # Unreal's start-up lines, the hardware line among them, carry no timestamp
        if found:
            when = datetime.strptime(found.group(1), "%Y.%m.%d-%H.%M.%S").replace(microsecond=int(found.group(2)) * 1000)
            launch["start"] = launch["start"] or when
            launch["end"] = when
            body = found.group(3)
        if "LogInit: OS:" in body:
            launch["hardware"] = " ".join(body.split("LogInit: OS:", 1)[1].split())
        elif "LogMemory: Physical Memory:" in body:
            launch["memory"] = body.rsplit(",", 1)[-1].strip()
        elif "Fatal error" in body or "=== Critical error" in body:
            launch["fatal"] = True
        elif "] DIAG " in body:
            diag = dict(re.findall(r"(\w+)=(\S+)", body.split("] DIAG ", 1)[1]))
        elif when and body.endswith(("VERDICT-OK", "VERDICT-BAD")):
            launch["verdicts"].append(dict(diag, when=when, ok=body.endswith("OK")))
            diag = {}
    return launch


def clock(seconds):
    return "%d:%02d" % divmod(int(seconds), 60)


def summarize(folders):
    """Returns the report text and the totals the roadmap targets are judged on."""
    out, testers = [], []
    for folder in map(Path, folders):
        logs = sorted(folder.rglob("InspectionStation*.log"))
        launches = [read_launch(p.read_text(encoding="utf-8-sig", errors="replace")) for p in logs]
        launches = sorted((l for l in launches if l["start"]), key=lambda l: l["start"])
        verdicts = [v for l in launches for v in l["verdicts"]]
        minutes = sum((l["end"] - l["start"]).total_seconds() for l in launches) / 60
        crashes = len([d for d in folder.rglob("Crashes/*") if d.is_dir()])
        day = max((int(v.get("day", 1)) for v in verdicts), default=0)
        right = sum(v["ok"] for v in verdicts)
        testers.append({"minutes": minutes, "verdicts": len(verdicts), "day": day, "launches": len(launches),
                        "fatal": sum(l["fatal"] for l in launches)})
        out.append("== %s" % folder.name)
        out.append("   %d launch(es), %.0f min played, %d crashed, %d ended without closing, %d crash report(s)%s" % (
            len(launches), minutes, testers[-1]["fatal"],
            sum(not l["closed"] and not l["fatal"] for l in launches), crashes,
            "" if list(folder.rglob("FEEDBACK*.txt")) else "   ** no FEEDBACK.txt **"))
        hardware = next((l for l in launches if l["hardware"]), None)
        if hardware:
            out.append("   PC: %s, RAM %s" % (hardware["hardware"], hardware["memory"]))
        for n, launch in enumerate(launches, 1):
            previous = launch["start"]
            for v in launch["verdicts"]:
                kind = ANOMALY.get(int(v.get("atype", -1)), "type " + v.get("atype", "?"))
                out.append("   launch %d  %6s  day %s  %-15s %-8s %-5s took %s%s" % (
                    n, clock((v["when"] - launch["start"]).total_seconds()), v.get("day", "?"), kind,
                    "seized" if v.get("acc") == "Y" else "released", "RIGHT" if v["ok"] else "WRONG",
                    clock((v["when"] - previous).total_seconds()),
                    "  (standing-order car)" if v.get("omatch") == "Y" else ""))
                previous = v["when"]
        out.append("   %d decision(s), %d right, reached day %d" % (len(verdicts), right, day))
    if testers:
        share = lambda test: "%d/%d" % (sum(map(test, testers)), len(testers))
        out += ["", "== All testers (targets from PRODUCTION-ROADMAP.md section 11)",
                "   finished their first car:  %s  (target: all)" % share(lambda t: t["verdicts"] > 0),
                "   reached day 2:             %s  (target: 70%% of demo starters)" % share(lambda t: t["day"] >= 2),
                "   median minutes played:     %.0f  (target: 30+)" % statistics.median(t["minutes"] for t in testers),
                "   launches without a crash:  %d/%d  (target: 99%%+)" % (
                    sum(t["launches"] - t["fatal"] for t in testers), sum(t["launches"] for t in testers)),
                "   understood the loop / felt clever: read FEEDBACK.txt questions 1 and 3 (target: 80% understand)"]
    return "\n".join(out), testers


def self_test():
    stamp = lambda s: "[2026.12.05-18.%s:000][ 10]" % s
    clean = "\n".join(["﻿Log file open, 12/05/26 13:00:00",
                       "LogInit: OS: Windows 11 [10.0], CPU: Test CPU , GPU: Test GPU",
                       stamp("00.00") + "LogInit: Display: Starting Game.",
                       stamp("00.01") + "LogMemory: Physical Memory: 1 MB used,  1 MB free, 16000.00 MB total",
                       stamp("03.30") + "LogBlueprintUserMessages: [BP_InspectableCar_C_0] DIAG day=1 atype=1 ord=0 vin=1234 omatch=N seiz=Y acc=Y money=450",
                       stamp("03.30") + "LogBlueprintUserMessages: [BP_InspectableCar_C_0] VERDICT-OK",
                       stamp("05.00") + "LogBlueprintUserMessages: [BP_InspectableCar_C_0] DIAG day=2 atype=0 ord=5 vin=5500 omatch=Y seiz=Y acc=N money=500",
                       stamp("05.00") + "LogBlueprintUserMessages: [BP_InspectableCar_C_0] VERDICT-BAD",
                       stamp("40.00") + "Log file closed, 12/05/26 13:40:00"])
    crashed = stamp("00.00") + "LogInit: OS: Windows 10\n" + stamp("02.00") + "LogWindows: Error: === Critical error: ==="
    with tempfile.TemporaryDirectory() as root:
        for name, text in (("ann/Saved/Logs/InspectionStation.log", clean),
                           ("bob/Saved/Logs/InspectionStation.log", crashed)):
            path = Path(root, name)
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8")
        Path(root, "ann/FEEDBACK.txt").write_text("x")
        report, testers = summarize([Path(root, "ann"), Path(root, "bob")])
    assert [t["verdicts"] for t in testers] == [2, 0] and [t["day"] for t in testers] == [2, 0], testers
    assert round(testers[0]["minutes"]) == 40 and testers[1]["fatal"] == 1, testers
    assert "contraband      seized   RIGHT took 3:30" in report and "released WRONG took 1:30  (standing-order car)" in report, report
    assert "finished their first car:  1/2" in report and "launches without a crash:  1/2" in report, report
    assert "no FEEDBACK.txt" in report.split("== bob")[1] and "no FEEDBACK" not in report.split("== bob")[0], report
    print(report)
    print("SELF_TEST_PASS")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif sys.argv[1:]:
        print(summarize(sys.argv[1:])[0])
    else:
        sys.exit(__doc__)
