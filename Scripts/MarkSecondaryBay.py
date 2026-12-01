"""Paint the pull-off and label it at the side facing the service garage."""
from pathlib import Path
import shutil
import unreal as u

level=u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
src=root/'Content/InspectionStation/Maps/Lvl_Garage.umap'
backup=root/'Saved/SecondaryInspection/Original/Lvl_Garage.umap'
if not backup.exists():
    shutil.copy2(src,backup)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
existing={a.get_actor_label():a for a in actors.get_all_level_actors()}
cube=u.load_asset('/Engine/BasicShapes/Cube')
def place(cls,name,x,y,z,yaw=0):
    loc=u.Vector(x,y,z)
    rot=u.Rotator(roll=0,pitch=0,yaw=yaw)
    actor=existing.get(name) or actors.spawn_actor_from_class(cls,loc,rot)
    assert actor.get_class()==cls.static_class()
    actor.modify()
    actor.set_actor_label(name)
    actor.set_actor_location_and_rotation(loc,rot,False,True)
    return actor
for side,x in [('Left',322),('Right',578)]:
    strip=place(u.StaticMeshActor,'SecondaryBayLine'+side,x,1230,0.6)
    mesh=strip.static_mesh_component
    mesh.set_static_mesh(cube)
    mesh.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    mesh.set_cast_shadow(False)
    strip.set_actor_scale3d(u.Vector(.06,5.2,.004))
# A pole-mounted workshop sign makes the walk from primary to secondary legible.
post=place(u.StaticMeshActor,'SecondaryBaySignpost',632,1260,64)
post.static_mesh_component.set_static_mesh(cube)
post.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
post.set_actor_scale3d(u.Vector(.05,.05,1.28))
plate=place(u.StaticMeshActor,'SecondaryBaySignboard',632,1260,138)
plate.static_mesh_component.set_static_mesh(cube)
plate.static_mesh_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
plate.set_actor_scale3d(u.Vector(1.26,.035,.31))
sign=place(u.TextRenderActor,'SecondaryBaySign',632,1257.8,138,-90)
text=sign.text_render
text.set_text('SECONDARY')
text.set_horizontal_alignment(u.HorizTextAligment.EHTA_CENTER)
text.set_vertical_alignment(u.VerticalTextAligment.EVRTA_TEXT_CENTER)
text.set_world_size(18)
text.set_text_render_color(u.Color(32,39,50,255))
assert level.save_current_level()
print('SECONDARY_BAY_MARKED')

