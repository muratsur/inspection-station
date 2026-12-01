"""Create a denser copy of the original panel for a reversible editor trial."""
import bpy
import bmesh

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath='D:/Projects/InspectionStation/Saved/OriginalGarageDoorInspection.fbx')
obj = bpy.data.objects.get('SM_MetalDoor_LOD0')
if obj is None or obj.type != 'MESH':
    raise RuntimeError('Original LOD0 was not found')
bm = bmesh.new()
bm.from_mesh(obj.data)
edges = [e for e in bm.edges if all(v.co.y > -35 and abs(v.co.x) < 118 for v in e.verts)
         and abs(e.verts[0].co.z - e.verts[1].co.z) > 8]
if not edges:
    raise RuntimeError('No panel edges selected')
bmesh.ops.subdivide_edges(bm, edges=edges, cuts=12, use_grid_fill=True)
bm.to_mesh(obj.data)
bm.free()
bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.export_scene.fbx(filepath='D:/Projects/InspectionStation/Saved/FlexibleGarageDoorTrial.fbx',
                         use_selection=True, object_types={'MESH'}, add_leaf_bones=False)
print('FLEXIBLE_DOOR_BUILT', len(edges), len(obj.data.vertices), len(obj.data.polygons))
