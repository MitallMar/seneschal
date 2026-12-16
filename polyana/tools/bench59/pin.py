from client import *
import sys
c=connect("PinWright")
path="/Game/Bench/BP_ForestWind"
def invoke(name,**args):
    t=time.perf_counter()
    resp=c.call("call",method=name,args=args)
    print(name,round(time.perf_counter()-t,3),resp[:300])
    if '"error":' in resp:raise RuntimeError(resp[:150])
if "bp" in sys.argv:
    invoke("blueprint.add_variable",path=path,variableName="WindActive",variableType="bool")
    invoke("blueprint.compile",path=path)
if "play" in sys.argv:
    invoke("editor.pie_status")
    invoke("editor.play")
    time.sleep(2)
    invoke("editor.pie_status")
    invoke("editor.stop")
    time.sleep(2)
    invoke("editor.pie_status")
