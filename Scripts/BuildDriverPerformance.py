"""Build seated driver motion in the owning editor, with PIE stopped."""
import unreal as u,json,math,re,shutil
from pathlib import Path
from editor_toolset.toolsets.blueprint import BlueprintTools as B
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'Saved/DriverPerformance';OUT.mkdir(exist_ok=True)
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop PIE before building'
CAR='/Game/InspectionStation/Blueprints/BP_InspectableCar'
car=u.load_asset(CAR)
backup=OUT/'BP_InspectableCar.before-performance.uasset'
if not backup.exists():shutil.copy2(ROOT/'Content/InspectionStation/Blueprints/BP_InspectableCar.uasset',backup)
base=u.load_asset('/Game/InspectionStation/Driver/JoshDrive_Anim_mixamo_com')
pose=base.get_anim_pose_at_frame(125,u.AnimPoseEvaluationOptions())
assets={}
def mul(a,b):
 return u.Quat(a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w,a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z)
for kind,duration in [('Idle',4),('Answer',2),('Followup',2)]:
 path='/Game/InspectionStation/Driver/Performance/A_Driver'+kind
 seq=u.load_asset(path) or u.EditorAssetLibrary.duplicate_asset('/Game/InspectionStation/Driver/JoshSeatPose_Anim',path)
 assert seq
 ctrl=seq.controller;ctrl.set_model(seq.data_model_interface);ctrl.open_bracket('Build seated '+kind)
 try:
  ctrl.set_frame_rate(u.FrameRate(30,1));ctrl.set_number_of_frames(u.FrameNumber(duration*30))
  for bone in pose.get_bone_names():
   t=pose.get_bone_pose(bone);rots=[]
   for i in range(duration*30+1):
    phase=i/(duration*30);angle=0;axis='x'
    if str(bone)=='Head':
     if kind=='Idle':angle=1.2*math.sin(2*math.pi*phase);axis='y'
     elif kind=='Answer':angle=5*math.sin(4*math.pi*phase)*math.sin(math.pi*phase)**2
     else:angle=9*math.sin(4*math.pi*phase)*math.sin(math.pi*phase)**2;axis='y'
    if str(bone)=='Neck' and kind=='Idle':angle=.5*math.sin(2*math.pi*phase)
    a=math.radians(angle)/2
    q=u.Quat(math.sin(a) if axis=='x' else 0,math.sin(a) if axis=='y' else 0,0,math.cos(a))
    rots.append(mul(t.rotation,q))
   assert ctrl.set_bone_track_keys(bone,[t.translation]*len(rots),rots,[t.scale3d]*len(rots),False),str(bone)
 finally:ctrl.close_bracket()
 assert u.EditorAssetLibrary.save_loaded_asset(seq)
 assets[kind]=seq.get_path_name()

def get(n):return '(Variables|Default|Get'+n+')'
def put(n,v):return '(Variables|Default|Set'+n+' '+v+')'
def q(s):return json.dumps(s)
def vec(x,y,z):return f'(Math|Vector|MakeVector :X {x} :Y {y} :Z {z})'
def pin(n,name,out=False):return next(p.pin_id for p in (B._get_node_info(n).output_pins if out else B._get_node_info(n).input_pins) if p.name==name)
def splice(g,source,name):
 out=pin(source,'then',True);links=list(next(p for p in B._get_node_info(source).output_pins if p.name=='then').connected_pins)
 if any(name in B._get_node_info(p.node).type_id for p in links):return
 n=B.create_node(g,'CallFunction|'+name,u.IntPoint(12000,3500))
 for p in links:B.break_pins(out,p)
 B.connect_pins(out,pin(n,'execute'))
 for p in links:B.connect_pins(pin(n,'then',True),p)
def fn(name,body):
 g=B.get_graph(car,name) or B.add_function_graph(car,name)
 code='(fn '+name+' () '+body+')';s=re.sub(r'"(?:\\.|[^"\\])*"','',code);assert s.count('(')==s.count(')')
 (OUT/(name+'.dsl')).write_text(code)
 B.write_graph_dsl(g,code);assert len(B.find_nodes(g,''))>1,name
 return g
fields={'DriverVisualReady':'bool','DriverVisualState':'int','DriverVisualUntil':'float','DriverVisualLastReply':'string','DriverVisualLastReaction':'string'}
for n,t in fields.items():
 if n not in B.list_variables(car):B.add_variable(car,n,t)
 B.set_variable_instance_editable(car,n,True)
B.compile_blueprint(car,True)
driver='driver';mesh=get('CarMesh');now='(Utilities|Time|GetGameTimeinSeconds)'
play=lambda kind:'(Components|Animation|PlayAnimation :self '+driver+' :NewAnimToPlay '+q(assets[kind])+' :bLooping true)'
fn('ResetDriverPerformance',put('DriverVisualReady','false')+put('DriverVisualState','0')+put('DriverVisualLastReply',q(''))+put('DriverVisualLastReaction',q('')))
# A new customer can use a different car mesh. Fit the seat on the first tick
# after reset, once the new mesh is installed. Its parent carries it thereafter.
def seat_at(anchor):
    offset = vec(-23.5, -3.66, -90.45)
    return f'(Transformation|SetRelativeLocationAndRotation :self {driver} :NewLocation (+ {anchor} {offset}) :NewRotation (Math|Rotator|MakeRotator :Yaw -90))'

seat = seat_at(vec(38.8, -40.7, 124.7))
for index in range(1, 5):
    bone = q(f'B_SUV0{index}_SW')
    exists = f'(Transformation|DoesSocketExist :self {mesh} :InSocketName {bone})'
    position = f'(Components|PoseableMesh|GetBoneLocationbyName :self {mesh} :BoneName {bone} :BoneSpace "ComponentSpace")'
    seat = f'(if {exists} {seat_at(position)} (else {seat}))'
initialize = (put('DriverVisualState', '0') + play('Idle')
              + f'(Rendering|SetVisibility :self {driver} :bNewVisibility true)'
              + f'(Transformation|SetRelativeScale3D :self {driver} :NewScale3D {vec(.92,.92,.92)})'
              + seat + put('DriverVisualReady', 'true'))
body = f"(if (not {get('DriverVisualReady')}) {initialize})"
# Only public conversation changes trigger reactions; no hidden-case lookup.
body+='(if (Utilities|String|NotEqualExactly(String) '+get('DriverReply')+' '+get('DriverVisualLastReply')+') '+put('DriverVisualLastReply',get('DriverReply'))+' (if (or '+get('AskedPurpose')+' (or '+get('AskedCargo')+' '+get('AskedHistory')+')) '+put('DriverVisualState','1')+put('DriverVisualUntil','(+ '+now+' 2)')+' (if '+get('DriverChallenged')+' '+play('Followup')+' (else '+play('Answer')+'))))'
body+='(if (Utilities|String|NotEqualExactly(String) '+get('DriverReaction')+' '+get('DriverVisualLastReaction')+') '+put('DriverVisualLastReaction',get('DriverReaction'))+' (if (Utilities|String|NotEqualExactly(String) '+get('DriverReaction')+' '+q('')+') '+put('DriverVisualState','1')+put('DriverVisualUntil','(+ '+now+' 2)')+play('Answer')+'))'
body+='(if (and (== '+get('DriverVisualState')+' 1) (>= '+now+' '+get('DriverVisualUntil')+')) '+put('DriverVisualState','0')+play('Idle')+')'
body='(bind driver (Utilities|Casting|CastToSkeletalMeshComponent :Object (Actor|GetComponentbyClass :ComponentClass '+q('/Script/Engine.SkeletalMeshComponent')+')) (:then '+body+') (:CastFailed))'
fn('UpdateDriverPerformance',body)
B.compile_blueprint(car,True)
g=B.get_graph(car,'EventGraph');tick=next(n for n in B.find_nodes(g,'') if B._get_node_info(n).type_id=='AddEvent|EventTick');splice(g,tick,'UpdateDriverPerformance')
g=B.get_graph(car,'ResetDriverInterview');entry=next(n for n in B.find_nodes(g,'') if isinstance(n,u.K2Node_FunctionEntry));splice(g,entry,'ResetDriverPerformance')
B.compile_blueprint(car,True)
assert u.EditorAssetLibrary.save_loaded_asset(car)
u.log('DRIVER_PERFORMANCE_BUILT')
