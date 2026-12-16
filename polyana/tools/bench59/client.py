import json,urllib.request as http,os,time,itertools
from pathlib import Path
from run import d,engine
class Client:
    def __init__(self,mode,port,token=None):
        self.url=f"http://127.0.0.1:{port}/mcp"
        self.ids=itertools.count(1)
        self.headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream"}
        if token:self.headers["Authorization"]="Bearer "+token
        self.opener=http.build_opener(http.ProxyHandler({}))
        info=self.rpc("initialize",protocolVersion="2025-11-25",capabilities={},clientInfo=dict(name="bench59",version="1"))
        if port==8000:
            ins=info["_meta"]["com.epicgames.unrealengine/instance"]
            p=d.parent/"Seneschal/lab/SeneschalLab.uproject" if mode=="pcg" else d/mode/"Trial.uproject"
            if not p.samefile(ins["projectFile"]) or not ins["engineVersion"].startswith("5.9."): raise RuntimeError("wrong project")
        self.rpc("notifications/initialized")
    def rpc(self,method,**params):
        msg=dict(jsonrpc="2.0",method=method,params=params)
        if not method.startswith("notifications/"):msg["id"]=next(self.ids)
        with self.opener.open(http.Request(self.url,json.dumps(msg).encode(),self.headers),timeout=45) as res:
            if sid:=res.headers.get("Mcp-Session-Id"):self.headers["Mcp-Session-Id"]=sid
            if "id" not in msg:return
            raw=res.read().decode().strip()
        for l in ([raw] if raw.startswith("{") else [s[5:] for s in raw.splitlines() if s.startswith("data:")]):
            obj=json.loads(l)
            if obj.get("id")==msg["id"]:
                if "error" in obj:raise RuntimeError(obj["error"])
                return obj["result"]
        raise RuntimeError("no response")
    def call(self,name,**args):
        r=self.rpc("tools/call",name=name,arguments=args)
        return "\n".join(x.get("text","") for x in r["content"])
    def py(self,src):
        return self.call("call_tool",toolset_name="editor_toolset.toolsets.python_scripting.PythonScriptingTools",tool_name="execute_python",arguments={"script":{"content":src}})
def connect(mode):
    if mode not in ("pcg","Base","PinWright","KismetAI"):raise ValueError(mode)
    base=Client(mode,8000)
    if mode=="Base" or mode=="pcg":return base
    if mode=="KismetAI":return Client(mode,8323,(engine/".kismet/mcp_token").read_text().strip())
    if mode=="PinWright":
        root=d/mode/"Saved/PinWright"
        return Client(mode,int((root/"gateway-port").read_text()),(root/"gateway-token").read_text().strip())
    raise ValueError(mode)
if __name__=="__main__":
    import sys
    mode=sys.argv[1]
    c=connect(mode)
    if len(sys.argv)==2:
        tools=c.rpc("tools/list")["tools"]
        print(len(tools),[t["name"] for t in tools][:28])
        (d/(mode+".json")).write_text(json.dumps(tools,indent=2))
