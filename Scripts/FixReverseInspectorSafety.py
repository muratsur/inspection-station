"""Stop the reversing customer car while the inspector occupies its rear approach."""
import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as BP
car=u.load_asset('/Game/InspectionStation/Blueprints/BP_InspectableCar')
graph=BP.get_graph(car,'EventGraph')
nodes={n.get_name():n for n in BP.find_nodes(graph)}
def node(name,kind,x):
    if name not in nodes:
        n=BP.create_node(graph,kind,u.IntPoint(x,5100))
        n.rename(name)
        nodes[name]=n
    return name
def pin(name,label,output=False):
    info=BP._get_node_info(nodes[name])
    return next(p for p in (info.output_pins if output else info.input_pins) if p.name==label).pin_id
def wire(src,port,dst,target):
    BP.connect_pins(pin(src,port,True),pin(dst,target))
end=node('K2Node_ReverseSafetyEnd','Utilities|Operators|Add',6000)
behind=node('K2Node_ReverseSafetyBehind','Utilities|Operators|Greater(>)',6300)
near=node('K2Node_ReverseSafetyNear','Utilities|Operators|Less(<)',6600)
blocked=node('K2Node_ReverseSafetyBlocked','Math|Boolean|ANDBoolean',6900)
wire('K2Node_CallFunction_6426','Y',end,'A')
wire('K2Node_CallFunction_6594','ReturnValue',end,'B')
wire('K2Node_CallFunction_6424','Y',behind,'A')
wire('K2Node_CallFunction_6426','Y',behind,'B')
wire('K2Node_CallFunction_6424','Y',near,'A')
wire(end,'ReturnValue',near,'B')
wire(behind,'ReturnValue',blocked,'A')
wire(near,'ReturnValue',blocked,'B')
wire(blocked,'ReturnValue','K2Node_Select_617','Option 1')
u.BlueprintEditorLibrary.compile_blueprint(car)
u.log('REVERSE_SAFETY_COMPILED')

