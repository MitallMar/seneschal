"""Keep only bind, surface and textures. Build fresh 30 Hz local channels, with no route."""
import sys
import struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *

def slot(base,key,label):
    folder=base/"source"/key
    spec,=[r for r in read(folder/"selection.json")["files"] if r["slot"]==label]
    f=folder/spec["path"]
    assert digest(f)==spec["sha256"]
    return f

def decode(f):
    b=f.read_bytes()
    magic,rev,length,size,kind=struct.unpack_from("<4sIII4s",b)
    assert magic==b"glTF" and rev==2 and length==len(b) and kind==b"JSON"
    amount,kind=struct.unpack_from("<I4s",b,20+size)
    assert kind==b"BIN\0" and amount+28+size==length
    return json.loads(b[20:20+size]),b[28+size:]

def local(r,D,P):
    assert norm(D[:,0]-np.eye(3)).max()<1e-6 and norm(P[:,0]).max()<1e-6
    gl=C@D@r.G
    p=P@C.T
    Q=gl.copy()
    T=p.copy()
    Q[:,1:]=tr(gl[:,r.parent[1:]])@gl[:,1:]
    T[:,1:]=mv(tr(gl[:,r.parent[1:]]),p[:,1:]-p[:,r.parent[1:]])
    q=Rotation.from_matrix(Q.reshape(-1,3,3)).as_quat().reshape(*Q.shape[:2],4)
    q[1:]*=np.cumprod(np.where((q[1:]*q[:-1]).sum(2,keepdims=True)<0,-1.,1.),axis=0)
    return q,T

def export(base,key,clips,dst):
    assert key in FORMS and clips and not dst.exists()
    r=Rig(base,key)
    g,raw=decode(slot(base,key,"glb"))
    assert len(g["skins"])==1 and len(g["meshes"])==1
    prim=g["meshes"][0]["primitives"]
    keep={g["skins"][0]["inverseBindMatrices"]}
    for p in prim:
        keep.update(p["attributes"].values())
        keep.add(p["indices"])
    # Shift26 stores two unused VEC4 streams (3,10) without attribute references.
    assert keep==set(range(15))-{3,10}
    remap={old:i for i,old in enumerate(sorted(keep))}
    for p in prim:
        p["attributes"]={a:remap[x] for a,x in p["attributes"].items()}
        p["indices"]=remap[p["indices"]]
    g["skins"][0]["inverseBindMatrices"]=remap[g["skins"][0]["inverseBindMatrices"]]
    g["animations"]=[]
    g["accessors"]=[g["accessors"][x] for x in sorted(keep)]
    views=g["bufferViews"]
    g["bufferViews"]=[]
    data=bytearray()
    def block(payload,options=None):
        data.extend(bytes(-len(data)%4))
        v=dict(options or {})
        v.update(buffer=0,byteOffset=len(data),byteLength=len(payload))
        data.extend(payload)
        g["bufferViews"].append(v)
        return len(g["bufferViews"])-1
    mapping={}
    for a in g["accessors"]+g["images"]:
        assert "sparse" not in a and "uri" not in a
        j=a["bufferView"]
        if j not in mapping:
            v=views[j]
            i=v.get("byteOffset",0)
            mapping[j]=block(raw[i:i+v["byteLength"]],v)
        a["bufferView"]=mapping[j]
    def accessor(x,kind):
        x=np.ascontiguousarray(x,dtype="<f4")
        assert np.isfinite(x).all()
        entry=dict(bufferView=block(x.tobytes()),componentType=5126,count=len(x),type=kind)
        if kind=="SCALAR":
            entry.update(min=[float(x[0])],max=[float(x[-1])])
        g["accessors"].append(entry)
        return len(g["accessors"])-1
    nodes={n["name"]:i for i,n in enumerate(g["nodes"])}
    for label,(D,P) in clips.items():
        assert P.shape==(len(D),N,3) and D.shape==(*P.shape,3)
        assert np.max(abs(D@tr(D)-np.eye(3)))<1e-5 and np.linalg.det(D).min()>.99999
        q,T=local(r,D,P)
        anim=dict(name=label,samplers=[],channels=[])
        times=accessor(np.arange(len(D))/30,"SCALAR")
        for j,n in enumerate(NAMES):
            for path,values in [("rotation",q[:,j]),("translation",T[:,j]),("scale",np.ones_like(T[:,j]))]:
                out=accessor(values,"VEC4" if path=="rotation" else "VEC3")
                anim["channels"].append(dict(sampler=len(anim["samplers"]),target=dict(node=nodes[n],path=path)))
                anim["samplers"].append(dict(input=times,output=out,interpolation="LINEAR"))
        g["animations"].append(anim)
    g["buffers"]=[dict(byteLength=len(data))]
    data.extend(bytes(-len(data)%4))
    header=json.dumps(g,separators=(",",":")).encode()
    header+=b" "*(-len(header)%4)
    dst.parent.mkdir(exist_ok=True,parents=True)
    with dst.open("xb") as stream:
        stream.write(struct.pack("<4sIII4s",b"glTF",2,28+len(header)+len(data),len(header),b"JSON"))
        stream.write(header)
        stream.write(struct.pack("<I4s",len(data),b"BIN\0"))
        stream.write(data)
    validate(dst,r,clips)
    return digest(dst)

def validate(dst,r,clips):
    g,b=decode(dst)
    def data(i):
        a=g["accessors"][i]
        v=g["bufferViews"][a["bufferView"]]
        assert a["componentType"]==5126 and "byteStride" not in v
        return np.frombuffer(b,dtype="<f4",count=v["byteLength"]//4,offset=v["byteOffset"]).reshape(a["count"],-1)
    assert [a["name"] for a in g["animations"]]==list(clips)
    for a in g["animations"]:
        D,P=clips[a["name"]]
        X=np.zeros_like(P)
        G=np.zeros_like(D)
        assert len(a["channels"])==3*N
        for c in a["channels"]:
            j=NAMES.index(g["nodes"][c["target"]["node"]]["name"])
            path=c["target"]["path"]
            s=a["samplers"][c["sampler"]]
            assert np.allclose(data(s["input"]).ravel(),np.arange(len(D))/30)
            x=data(s["output"])
            if path=="translation":
                X[:,j]=x
            elif path=="rotation":
                G[:,j]=Rotation.from_quat(x).as_matrix()
            else:
                assert np.all(x==1)
        for j in range(1,N):
            p=r.parent[j]
            X[:,j]=X[:,p]+mv(G[:,p],X[:,j])
            G[:,j]=G[:,p]@G[:,j]
        assert norm(X@C-P).max()<2e-6 and angle(C.T@G,D@r.G).max()<.001

if __name__=="__main__":
    base=Path(sys.argv[1])
    a=load(base/"corpus/smoke/poses.npz")
    clips={"Probe":(a["D"][:3],a["P"][:3])}
    print("PROBE",export(base,"F01",clips,base/"probe/probe.glb"))
