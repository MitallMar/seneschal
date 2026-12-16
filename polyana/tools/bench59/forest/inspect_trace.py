import sys,json,time,re
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,"C:/Polyana/Tools/Bench59")
from trace59 import call,tool
def query(group,method,**kw):
    return tool("call_tool",toolset_name="trace-"+group,tool_name="trace_"+method,arguments=kw)
def batch(req):
    op=tool("trace_open",file_path=str(root/"flight.utrace"),include_gpu=True,include_asset_loading=True,include_csv_frames=True)
    t=time.perf_counter()
    result=list(call(op,*req))
    print("seconds",round(time.perf_counter()-t,2),len(result),len(req)+1,flush=True)
    if len(result)!=len(req)+1:raise RuntimeError("partial response")
    data=[]
    for r in result:
        if r.get("isError") or "content" not in r:raise RuntimeError(str(r)[:300])
        data.append(json.loads(r["content"][0]["text"]))
    return data
def save(n,o):(root/n).write_text(json.dumps(o,indent=2))
if __name__=="__main__":
    info,logs,gpu=batch([query("logs","log_messages",category="LogPython",min_verbosity="log",max_messages=4000),query("gpu","gpu_overview",budget_ms=1000/30)])
    print(str(info)[:380],str(gpu)[:350])
    save("overview.json",[info,gpu])
    marks={}
    for x in logs["messages"]:
        m=re.search(r"S59 BF_(START|END)_((?:main|detail|repeat)\d\d) ",x["message"])
        if m:marks.setdefault(m[2],{})[m[1]]=x["time"]
    save("marks.json",marks)
    print("marked",len(marks),logs["total_matched"])
    assert len(marks)==27
    req=[]
    for k,m in marks.items():
        a=dict(start_time=m["START"],end_time=m["END"])
        req.extend([query("gpu","gpu_frame_summary",budget_ms=1000/30,top_n=4,**a),query("gpu","gpu_queues",**a),query("assets","asset_load_requests",**a)])
    data=batch(req)[1:]
    result={k:dict(zip(["gpu","queues","assets"],data[i*3:i*3+3])) for i,k in enumerate(marks)}
    save("windows.json",result)
    print(str(result["main11"])[:1200])
