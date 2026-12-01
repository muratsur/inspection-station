"""Extract and subdivide a test copy of the original garage door panel."""
import bpy
import bmesh

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath='D:/Projects/InspectionStation/Saved/OriginalGarageDoorInspection.fbx')
obj = bpy.data.objects['SM_MetalDoor_LOD0']
bm = bmesh.new()
bm.from_mesh(obj.data)
# Remove the rails behind the panel and trim the edges, keeping the frame in a
# separate stationary copy. Blender's FBX import reverses the Y direction.
for origin, normal in [((118, 0, 0), (1, 0, 0)), ((-118, 0, 0), (-1, 0, 0)), ((0, -35, 0), (0, -1, 0))]:
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, dist=0.0001, plane_co=origin,
                           plane_no=normal, clear_outer=True, clear_inner=False)
if not bm.faces:
    raise RuntimeError('No panel geometry remains')
bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=4, use_grid_fill=True)
bm.to_mesh(obj.data)
bm.free()
bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.export_scene.fbx(filepath='D:/Projects/InspectionStation/Saved/OriginalPanelDenseTrial.fbx',
                         use_selection=True, object_types={'MESH'}, add_leaf_bones=False)
print('ORIGINAL_PANEL_BUILT', len(obj.data.vertices), len(obj.data.polygons))
