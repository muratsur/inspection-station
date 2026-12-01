"""Parse the exported text of the car blueprint and the HUD for the nodes that read ExhaustRepair.

Run standalone (no editor): the export commandlet writes the .T3D and then dies on shutdown, so the
parsing cannot live in the same process. Nested Begin Object records make block-based parsing
unreliable, so this walks line windows instead: for every MemberName="ExhaustRepair" it takes the
nearest preceding node record and graph, then the LinkedTo targets of that node.
"""
import re
import sys

PATHS = ("Saved/Underbody/text/Game/InspectionStation/Blueprints/BP_InspectableCar.T3D",
         "Saved/Underbody/text/Game/InspectionStation/UI/WBP_HUD.T3D")
TARGET = "ExhaustRepair"
BEGIN = re.compile(r'^\s*Begin Object (?:Class=\S+ )?Name="([^"]+)"')
GRAPH = re.compile(r'^\s*Begin Object Class=\S*EdGraph Name="([^"]+)"')
FUNC = re.compile(r'FunctionReference=\(.*?MemberName="([^"]+)"')

for path in PATHS:
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError as err:
        print("NODE_READ_FAIL %s %s" % (path, repr(err)[:80]))
        continue
    assets = path.rsplit("/", 1)[-1]

    # name -> function called, for resolving LinkedTo targets (names are unique enough in practice).
    called = {}
    for line in lines:
        hit = BEGIN.match(line)
        if hit:
            last = hit.group(1)
            called.setdefault(last, None)
        elif last is not None:
            fn = FUNC.search(line)
            if fn:
                called[last] = fn.group(1)

    graph = None
    found = 0
    for index, line in enumerate(lines):
        hit = GRAPH.match(line)
        if hit:
            graph = hit.group(1)
            continue
        if 'MemberName="%s"' % TARGET not in line or "VariableReference" not in line:
            continue
        node = None
        for back in range(index, max(-1, index - 40), -1):
            hit = BEGIN.match(lines[back])
            if hit:
                node = hit.group(1)
                break
        feeds = []
        for forward in range(index, min(len(lines), index + 60)):
            if forward > index and BEGIN.match(lines[forward]):
                break
            for target in re.findall(r"LinkedTo=\((\w+) ", lines[forward]):
                feeds.append("%s[%s]" % (target, called.get(target) or "variable get"))
        found += 1
        print("NODE_REF asset=%s graph=%s node=%s feeds=%s"
              % (assets, graph, node, " ".join(feeds) or "<nothing connected>"))
    print("NODE_REF_TOTAL asset=%s nodes=%d" % (assets, found))
sys.exit(0)
