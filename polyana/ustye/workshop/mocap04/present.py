"""Offline viewer data. Immutable imported pose streams, source material and timeline diagnostics."""
import sys
import base64
import csv
import shutil
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gltf import *
from audit import phase
from gesture import edges
from import04 import decode_engine

def encode(b):
    return base64.b64encode(b).decode("ascii")

def floats(a):
    return encode(np.ascontiguousarray(a,dtype="<f4").tobytes())

def glmodel(base,key):
    r=Rig(base,key)
    g,b=decode(slot(base,key,"glb"))
    def get(i):
        a=g["accessors"][i]
        buf=g["bufferViews"][a["bufferView"]]
        dtype={5121:"u1",5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]]
        assert "byteStride" not in buf
        width={"SCALAR":1,"VEC3":3,"VEC2":2,"VEC4":4}[a["type"]]
        return np.frombuffer(b,dtype=dtype,offset=a.get("byteOffset",0)+buf.get("byteOffset",0),
                             count=a["count"]*width).reshape(-1,width)
    palette=np.array([NAMES.index(g["nodes"][i]["name"]) for i in g["skins"][0]["joints"]])
    parts=[]
    indices=[]
    first=0
    for p in g["meshes"][0]["primitives"]:
        raw={k:get(i) for k,i in p["attributes"].items()}
        assert (raw["WEIGHTS_0"][:,0]==1).all()
        owner=palette[raw["JOINTS_0"][:,0]]
        v=raw["POSITION"]@C-r.P[owner]
        normal=raw["NORMAL"]@C
        parts.append(np.column_stack([v,normal,raw["TEXCOORD_0"],owner,BGR[owner,::-1]/255]))
        indices.append(get(p["indices"]).astype(int).ravel()+first)
        first+=len(v)
    def map_image(tex):
        buf=g["bufferViews"][g["images"][g["textures"][tex]["source"]]["bufferView"]]
        start=buf["byteOffset"]
        image=b[start:start+buf["byteLength"]]
        return "data:image/png;base64,"+encode(image)
    assert first<65536
    return dict(data=floats(np.vstack(parts)),indices=encode(np.concatenate(indices).astype("<u2").tobytes()),
                color=map_image(0),tri=len(r.tri),scale=SCALE[key],parents=r.parent.tolist())

def poses(a):
    # GPU uses q.xyzw and bind-relative translations per bone, already in Blender axes.
    D=a["D"]
    q=Rotation.from_matrix(D.reshape(-1,3,3)).as_quat().reshape(len(D),N,4)
    return dict(n=len(D),q=floats(q),p=floats(a["P"]),path=floats(a["path"][:,0]),
                x=floats(a["xyz"][:,33:45]),mesh=floats(a["peak"]*1000),low=floats(a["low"]*1000),
                rot=floats(a["rot"].max(1)),centres=floats(np.max(a["centres"],axis=1)))

def javascript(f,key,value):
    f.parent.mkdir(exist_ok=True,parents=True)
    f.write_text("window."+key+"="+json.dumps(value,separators=(",",":"),ensure_ascii=False,allow_nan=False)+";\n",encoding="utf-8")

def assets(base):
    for k in FORMS:
        javascript(base/"view"/(k+".js"),"mesh"+k,glmodel(base,k))

def tables(base):
    dst=base/"metrics"
    menu={}
    rows=list(csv.DictReader((dst/"godot.csv").open(encoding="utf-8")))
    rows+=list(csv.DictReader((dst/"final/godot.csv").open(encoding="utf-8")))
    for row in rows:
        k,m,name=row["key"],row["method"],row["clip"]
        label=k+"-"+name
        d=menu.setdefault(label,dict(key=k,clip=name,methods={}))
        path=dst/"final" if m in ("shared","final") else dst
        data=load(path/"traces"/(m+"_"+k+"_"+name+".npz"))
        if "ground" not in d:
            ground,_=phase(base,Rig(base,k),name,len(data["D"]))
            d["ground"]=encode(ground.astype(np.uint8).tobytes())
        d["methods"][m]=dict(**poses(data),summary=row)
    assert len(menu)==10
    javascript(base/"view/data.js","TAKES",menu)

def clips(base):
    root=base/"wan"
    rows=list(csv.DictReader((root/"results.csv").open(encoding="utf-8")))
    out={}
    for row in rows:
        k,m,name=row["run"],row["mode"],row["command"]
        folder=root/"guide" if m=="input" else root/"runs"/k
        f=folder/((name if m=="input" else m+"-"+name)+".npz")
        images=load(f)["bgr"]
        if m=="input":
            control=edges(images)
            (base/"view"/"wan").mkdir(parents=True,exist_ok=True)
            stable=np.min(control[::8],axis=0)
            assert cv2.imwrite(str(base/"view"/"wan"/("fixed-"+name+".png")),stable)
        entry=out.setdefault(k+"-"+m,{})
        entry[name]=row
        for i,img in enumerate(images):
            p=base/"view"/"wan"/(k+"-"+m+"-"+name+"-"+str(i)+".webp")
            p.parent.mkdir(parents=True,exist_ok=True)
            assert cv2.imwrite(str(p),img,[cv2.IMWRITE_WEBP_QUALITY,96])
            if m=="input":
                assert cv2.imwrite(str(p.with_name("edges-"+name+"-"+str(i)+".png")),control[i])
    javascript(base/"view/videos.js","VIDEOS",out)

def five(base):
    from gesture import SIZE,WIDTH,PAD
    r=Stage(base,"F01")
    file=base/"view/videos.js"
    out=json.loads(file.read_text(encoding="utf-8").split("=",1)[1].strip().rstrip(";"))
    scores=read(base/"wan/five/score.json")
    entry={}
    for name in ("in","out"):
        data=load(base/"wan/five"/(name+".npz"))
        row=scores["Five_"+name]
        entry[name]=dict(mode="five_local",run="rig",time=row["fit_s"],
                         seed_error=row["five"]["seeds"][1],gap_error=row["godot"]["gaps"][1])
        for i,(D,P) in enumerate(zip(data["D"],data["P"])):
            img=np.hstack([v[PAD:PAD+WIDTH,PAD:PAD+WIDTH] for v,u,vis in r.frames(D,P,SIZE)])
            path=base/"view/wan"/f"rig-five_local-{name}-{i}.webp"
            assert cv2.imwrite(str(path),img,[cv2.IMWRITE_WEBP_QUALITY,96])
    out["rig-five_local"]=entry
    javascript(file,"VIDEOS",out)

def eyes(base):
    from score import keys
    out={}
    folder=base/"view"/"shots"
    folder.mkdir(exist_ok=True,parents=True)
    for tag,rec in keys(base).items():
        file=tag+"-448.npz"
        film=base/"films"/file
        image=load(film)["bgr"]
        truth=load(base/"vault"/file)
        assert truth["film"]==digest(film)
        item=dict(tag=tag,n=len(image),uv=floats(truth["uv"][:,:,33:45]),
                  visible=encode(truth["visible"][:,:,33:45].astype(np.uint8).tobytes()))
        for variant,where in [("base",base/"observed"),("tuned",base/"adapt/pred")]:
            a=load(where/file)
            assert a["film"]==truth["film"]
            item[variant]=dict(uv=floats(a["uv"][:,:,33:45]),conf=floats(a["conf"][:,:,33:45]))
        for i,row in enumerate(image):
            assert cv2.imwrite(str(folder/f"{tag}-{i}.png"),np.hstack(row))
        out[rec["asset"]+"-"+rec["clip"]]=item
    javascript(base/"view/eyes.js","EYES",dict(cut=read(base/"network/lock.json")["cut"],clips=out))

def page(base):
    for file in ("index.html","display.js","viewer.css"):
        shutil.copyfile(HERE/file,base/file)

if __name__=="__main__":
    for job in sys.argv[2:]:
        {"assets":assets,"tables":tables,"clips":clips,"page":page,"five":five,"eyes":eyes}[job](Path(sys.argv[1]))
