"""LG-097. Manually drive the interactive queue in factory-startup background Blender."""
import sys,time,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import kitbash_landscape_generator as lg
lg.register()
class InteractiveApp:
    background=False
    def __getattr__(self,name): return getattr(bpy.app,name)
class Interactive:
    app=InteractiveApp()
    def __getattr__(self,name): return getattr(bpy,name)
lg.bpy=Interactive()
bpy.context.scene.lg_type_key='mountains'
bpy.ops.landscape.add()
ob=bpy.context.object
ob.lg.size_x=ob.lg.size_y=200
ob.lg.final=ob.lg.ultra=False
def strength():
    return lg.nodes.input_socket(lg.landscape_modifier(ob),'Erosion').value
def settle(label):
    start=time.monotonic()
    while lg._pending or lg._jobs:
        lg._erosion_timer()
        time.sleep(.03)
        assert time.monotonic()-start<90
    key=ob.get('lg_erosion_key','')
    print('CHECK',label,ob.lg.type_key,round(time.monotonic()-start,2),strength(),key[:8],flush=True)
    return key
print(bpy.app.version_string,ob.lg.size_x,ob.lg.size_y,flush=True)
scene=bpy.context.scene
# Use the same operator as the list and grid, including automatic naming.
def pick(k):
    previous=ob.name
    bpy.ops.landscape.pick_type(type_key=k)
    print("PICK",previous,"->",ob.name,"queued",list(lg._pending),flush=True)
    assert ob.lg.type_key==k
    return lg._pending.get(ob.name)
pick("mesa")
mesa=settle("picker")
assert strength()==1 and mesa==ob.get("lg_erosion_want"), "Picker dropped Mesa erosion"
pick("canyon")
pick("mesa")
assert settle("return")==mesa and strength()==1
ob.name="Mike terrain"
pick("canyon")
pick("dunes")
settle("no erosion")
assert ob.name=="Mike terrain" and strength()==0
pick("glacial")
time.sleep(.4)
lg._erosion_timer()
assert lg._jobs
request=pick("badlands")
assert settle("in flight")==request[1] and strength()==1
assert ob.name=="Mike terrain"
print("LG-097 PASS",flush=True)
