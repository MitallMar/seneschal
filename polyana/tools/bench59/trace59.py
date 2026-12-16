import json,subprocess as sp,sys
from run import engine,d
def call(*items):
    req=[("initialize",dict(protocolVersion="2025-11-25",capabilities={},clientInfo=dict(name="bench",version="1"))),("notifications/initialized",{}),*items]
    lines=[json.dumps(dict(jsonrpc="2.0",method=m,params=p,**({} if i==1 else {"id":i}))) for i,(m,p) in enumerate(req)]
    proc=sp.run([engine/"UnrealInsightsMCP.exe"],input=("\n".join(lines)+"\n").encode(),capture_output=True,timeout=120,creationflags=sp.CREATE_NO_WINDOW)
    for line in proc.stdout.splitlines():
        if line.startswith(b"{"):
            r=json.loads(line)
            if r.get("id",0)>=2: yield r.get("result",r)
def tool(n,**kw): return ("tools/call",dict(name=n,arguments=kw))
if __name__=="__main__":
    print(json.dumps(next(call(("tools/list",{})))["tools"]))
def report(folder):
    import time
    if Path(folder).name!=folder or folder in ("",".",".."):raise ValueError(folder)
    p=d/"runs"/folder/"run.utrace"
    t=time.perf_counter()
    req=[tool("trace_open",file_path=str(p),include_asset_loading=True),
        tool("call_tool",toolset_name="trace-logs",tool_name="trace_log_messages",arguments=dict(category="LogPython",min_verbosity="log",max_messages=500)),
        tool("call_tool",toolset_name="trace-assets",tool_name="trace_asset_load_requests",arguments={}),
        tool("call_tool",toolset_name="trace-logs",tool_name="trace_log_summary",arguments={})]
    result=list(call(*req))
    print("seconds",round(time.perf_counter()-t,3))
    (p.parent/"analysis.json").write_text(json.dumps(result,indent=2))
    for r in result:print(str(r)[:240])

def frames(folder):
    if Path(folder).name!=folder or folder in ("",".",".."):raise ValueError(folder)
    p=d/"runs"/folder/"run.utrace"
    req=[tool("trace_open",file_path=str(p))]
    for n in ("trace_frame_summary","trace_hitch_analysis"):
        req.append(tool("call_tool",toolset_name="trace-cpu",tool_name=n,arguments={}))
    data=list(call(*req))
    (p.parent/"frames.json").write_text(json.dumps(data,indent=2))
    for obj in data:print(obj["content"][0]["text"][:360])
