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
ob.lg.style="linear"
settle("no erosion")
assert ob.name=="Mike terrain" and strength()==0
# Simulate a still-running Star worker so a fast CPU cannot hide the cached-map race (LG-094 review).
import threading
ob.lg.style="crescent"
crescent=settle("crescent")
assert crescent and strength()==1, f"Expected cached Crescent, got {crescent!r} at {strength()}"
ob.lg.style="star"
star=lg._pending[ob.name][1]
lg._jobs[ob.name]={"key":star,"thread":threading.current_thread()}
try:
    ob.lg.style="crescent"
    assert strength()==1 and ob.get("lg_erosion_want")==crescent, "Crescent cache did not return"
    ob.lg.style="star"
    assert ob.get("lg_erosion_want")==star and strength()==0, f"Pending Star showed stale map at {strength()}"
finally:
    lg._jobs.pop(ob.name,None)
lg.sync_object(ob)
assert settle("star")==star and strength()==1, "Star did not finish with the requested map"
pick("glacial")
time.sleep(.4)
lg._erosion_timer()
assert lg._jobs
request=pick("badlands")
assert settle("in flight")==request[1] and strength()==1
assert ob.name=="Mike terrain"
print("LG-097 PASS",flush=True)
