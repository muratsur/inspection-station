import bpy
from collections import Counter
bpy.ops.import_scene.fbx(filepath='D:/Projects/InspectionStation/Saved/OriginalGarageDoorInspection.fbx')
for obj in bpy.data.objects:
    if obj.type != 'MESH':
        continue
    mesh = obj.data
    print('DOOR_TOPOLOGY', obj.name, 'vertices', len(mesh.vertices), 'faces', len(mesh.polygons))
    for axis in range(3):
        vals = [v.co[axis] for v in mesh.vertices]
        print('DOOR_AXIS', axis, 'range', min(vals), max(vals), 'distinct_rounded', len(set(round(x, 2) for x in vals)))
