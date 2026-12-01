"""Build four rigid door leaves and the stationary track from the original LOD0."""
import bpy,bmesh,os,sys,csv,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Scripts'))
from garage_track_path import H,hinges
dest=root/'Saved'/'TrackDoorBuild'
dest.mkdir(exist_ok=True)
bpy.ops.import_scene.fbx(filepath=str(root/'Saved'/'OriginalGarageDoorInspection.fbx'))
source=bpy.data.objects['SM_MetalDoor_LOD0']
# Classify intact connected pieces before slicing, so a rail or motor cannot become a leaf.
for section in [-1,0,1,2,3]:
 obj=source.copy(); obj.data=source.data.copy(); bpy.context.collection.objects.link(obj)
 bm=bmesh.new();bm.from_mesh(obj.data)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.005)
 pending=set(bm.verts); remove=[]
 while pending:
  seed=pending.pop(); island={seed};q=[seed]
  while q:
   for e in q.pop().link_edges:
    w=e.verts[0] if e.verts[0] not in island else e.verts[1]
    if w in pending: pending.remove(w);island.add(w);q.append(w)
  pts=[v.co for v in island]
  panel=max(abs(p.x) for p in pts)<111 and min(p.y for p in pts)>-10 and max(p.z for p in pts)<290
  arm=max(abs(p.x) for p in pts)<2 and min(p.y for p in pts)<-50 and max(p.y for p in pts)>-8
  if (section<0)==panel or arm: remove.extend(island)
 bmesh.ops.delete(bm,geom=remove,context='VERTS')
 if section>=0:
  for z,n in [(section*H+.18,-1),((section+1)*H-.18,1)]:
   bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,plane_co=(0,0,z),plane_no=(0,0,n),clear_outer=True)
  for v in bm.verts:v.co.z-=section*H
  # Cap the open edges between the two textured faces.
  for z in [.2,H-.2]:
   vs=[v for v in bm.verts if abs(v.co.z-z)<.08 and abs(abs(v.co.x)-110.8)<.3]
   if len(vs)>=4:
    corners=[min(vs,key=lambda v:(v.co.x-x)**2+(v.co.y-y)**2) for x,y in [(-111,-7),(111,-7),(111,7),(-111,7)]]
    if len(set(corners))==4:
     try: bm.faces.new(corners if z>1 else corners[::-1])
     except ValueError: pass
 else:
  # Extend the straight rear rail and move its end stop together, leaving the bend intact.
  for v in bm.verts:
   if v.co.y < -225: v.co.y-=55
 assert len(bm.faces)>0
 bm.to_mesh(obj.data);bm.free()
 name='SM_TrackFrame' if section<0 else 'SM_TrackLeaf'+str(section)
 obj.name=name;bpy.ops.object.select_all(action='DESELECT');obj.select_set(True)
 bpy.ops.export_scene.fbx(filepath=str(dest/(name+'.fbx')),use_selection=True,object_types={'MESH'},add_leaf_bones=False)
 if section>=0:
  with (dest/('CV_Track'+str(section)+'.csv')).open('w',newline='') as f:
   writer=csv.writer(f)
   for k in range(257):
    u=k/256; p=hinges(u*250);a,b=p[section:section+2]
    assert abs(math.dist(a,b)-H)<.001
    writer.writerow([5.66+324.34*u,a[0],a[1]-324.34*u,math.degrees(math.atan2(b[0]-a[0],b[1]-a[1]))])
print('TRACK_FRAME_AND_FOUR_LEAVES_BUILT')
