"""Fit the service lift to the two customer chassis at the existing four arm tips."""
import shutil
from pathlib import Path
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

root = Path(__file__).resolve().parents[1]
backup = root / 'Saved/ServiceLift/Original'
backup.mkdir(parents=True, exist_ok=True)
for relative in ['BP_BayLift.uasset', 'Maps/Lvl_Garage.umap']:
    src = root / 'Content/InspectionStation' / relative
    if not (backup / src.name).exists():
        shutil.copy2(src, backup / src.name)
level = u.get_editor_subsystem(u.LevelEditorSubsystem)
level.load_level('/Game/InspectionStation/Maps/Lvl_Garage')
actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
car = next(a for a in actors if a.get_actor_label() == 'InspectableCar')
bp = u.load_asset('/Game/InspectionStation/BP_BayLift')
for name in ['CarriageHeight', 'ContactTravel']:
    if name not in B.list_variables(bp):
        B.add_variable(bp, name, 'float')
B.compile_blueprint(bp, True)
# Both original telescoping pad meshes top out at Z=24.4. The underside
# at the four pad centers is 36.78 on SUV01 and 27.32 on SUV02.
dsl = """
(fn UpdateServiceLift ()
  (bind car (Actor|GetActorOfClass :ActorClass "/Game/InspectionStation/Blueprints/BP_InspectableCar.BP_InspectableCar_C"))
  (bind pos (Transformation|GetActorLocation :self car))
  (if (and (== (Class|BPInspectableCar|GetPhase :self car) 1) (and (> (.x pos) 420.0) (< (.x pos) 480.0)))
    (if (== (Class|BPInspectableCar|GetVariantIdx :self car) 1)
      (Variables|Default|SetContactTravel 12.38)
      (else (Variables|Default|SetContactTravel 2.92)))
    (if (Variables|Default|GetRaised)
      (Variables|Default|SetCarriageHeight (+ (Variables|Default|GetCarriageHeight) (* (Utilities|Time|GetWorldDeltaSeconds) 110.0)))
      (else (Variables|Default|SetCarriageHeight (- (Variables|Default|GetCarriageHeight) (* (Utilities|Time|GetWorldDeltaSeconds) 110.0)))))
    (if (> (Variables|Default|GetCarriageHeight) (+ 205.0 (Variables|Default|GetContactTravel))) (Variables|Default|SetCarriageHeight (+ 205.0 (Variables|Default|GetContactTravel))))
    (if (< (Variables|Default|GetCarriageHeight) 0.0) (Variables|Default|SetCarriageHeight 0.0))
    (if (> (Variables|Default|GetCarriageHeight) (Variables|Default|GetContactTravel))
      (Transformation|SetActorLocation :self car :NewLocation (Math|Vector|MakeVector (.x pos) (.y pos) (- (Variables|Default|GetCarriageHeight) (Variables|Default|GetContactTravel))))
      (else (Transformation|SetActorLocation :self car :NewLocation (Math|Vector|MakeVector (.x pos) (.y pos) 0.0))))
    (else (Variables|Default|SetRaised false) (Variables|Default|SetCarriageHeight 0.0)))
  (for arm (Actor|GetAllActorsWithTag "LiftCarriage")
    (Transformation|SetActorLocation :self arm :NewLocation (Math|Vector|MakeVector (.x (Transformation|GetActorLocation :self arm)) (.y (Transformation|GetActorLocation :self arm)) (Variables|Default|GetCarriageHeight)))))
"""
graph = B.get_graph(bp,'UpdateServiceLift') or B.add_function_graph(bp,'UpdateServiceLift')
B.write_graph_dsl(graph,dsl)
assert len(B.find_nodes(graph,'')) > 20
event = B.get_graph(bp,'EventGraph')
tick = next(n for n in B.find_nodes(event,'') if B._get_node_info(n).type_id.endswith('|EventTick'))
out = next(p for p in B._get_node_info(tick).output_pins if p.name=='then')
if not any(B._get_node_info(p.node).type_id.endswith('|UpdateServiceLift') for p in out.connected_pins):
    call = B.create_node(event,'CallFunction|UpdateServiceLift',u.IntPoint(400,0))
    for p in list(out.connected_pins):
        B.break_pins(out.pin_id,p)
    B.connect_pins(out.pin_id,next(p.pin_id for p in B._get_node_info(call).input_pins if p.name=='execute'))
B.compile_blueprint(bp,True)
assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
pos = car.get_actor_location()
car.modify()
car.set_actor_location(u.Vector(pos.x,pos.y,0),False,True)
assert level.save_current_level()
print('SERVICE_LIFT_SAVED', car.get_actor_location())


