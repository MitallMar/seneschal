"""Check source GLB samples and the actual imported Godot tracks."""
import json, struct, sys, collections
from pathlib import Path

def read(path):
    b=path.read_bytes()
    magic,ver,n,jslen,t=struct.unpack_from("<4s4I",b)
    if magic!=b'glTF' or ver!=2 or len(b)!=n or t!=0x4e4f534a:raise ValueError("Not a GLB 2.0 container")
    j=json.loads(b[20:20+jslen])
    raw=memoryview(b)[28+jslen:]
    return j,raw

def audit(path,report,index):
    source,buf=read(path)
    imported=json.loads(report.read_text(encoding="utf-8-sig"))
    clips=json.loads(index.read_text(encoding="utf-8-sig"))
    fps=clips["fps"]
    errors=[]
    def expect(ok,msg):
        if not ok: errors.append(msg)
    def times(num):
        acc=source['accessors'][num]
        assert acc['type']=='SCALAR' and acc['componentType']==5126
        view=source['bufferViews'][acc['bufferView']]
        addr=view.get('byteOffset',0)+acc.get('byteOffset',0)
        return struct.unpack_from('<%df'%acc['count'],buf,addr)
    def node(n): return source['nodes'][n]['name']
    joints={node(j) for skin in source["skins"] for j in skin["joints"]}
    expect(joints==set(imported["bones"]),"joint mismatch "+str(joints^set(imported["bones"])))
    count=0
    for mesh in source["meshes"]:
        for p in mesh["primitives"]:
            for f in ["POSITION","NORMAL","JOINTS_0","WEIGHTS_0","TEXCOORD_0"]:
                expect(f in p["attributes"],"missing "+f)
            if "indices" in p: count+=source["accessors"][p["indices"]]["count"]//3
            else: count+=source["accessors"][p["attributes"]["POSITION"]]["count"]//3
    expect(count==imported["tris"],f"triangles {count} vs {imported['tris']}")
    ids={"translation":"1","rotation":"2","scale":"3"}
    expect({a["name"] for a in source["animations"]}==set(clips["clips"]),"source names")
    expect(set(imported["clips"])==set(clips["clips"]),"imported names")
    keys=channels=0
    for a in source["animations"]:
        name=a["name"]
        if name not in imported["clips"]: continue
        k=imported["clips"][name]
        duration=clips["clips"][name]["duration"]
        expect(abs(k["length"]-duration)<.00003,name+" duration")
        for ch in a["channels"]:
            tg=ch["target"]
            id=node(tg["node"])+"|"+ids[tg["path"]]
            ts=times(a["samplers"][ch["sampler"]]["input"])
            channels+=1
            keys+=len(ts)
            if id not in k["tracks"]:
                errors.append(name+" "+id+" missing track")
                continue
            n,err=k["tracks"][id]
            expect(abs(ts[-1]-duration)<.00003,name+" "+id+" endpoint")
            expect(len(ts)==n,name+" "+id+f" lost samples {len(ts)} -> {n}")
            expect(max(abs(t-i/fps) for i,t in enumerate(ts))<.00003,name+" "+id+" source sample times")
            expect(err<.00003,name+" "+id+" engine sample times")
    print(f"{path.stem}: {len(joints)} joints, {count} triangles, {len(source['animations'])} clips, {channels} channels, {keys} keys; {len(errors)} deviations")
    if errors:
        print(*errors[:8],sep="\n")
        raise SystemExit(1)

if __name__=="__main__":
    audit(*(Path(x) for x in sys.argv[1:]))
