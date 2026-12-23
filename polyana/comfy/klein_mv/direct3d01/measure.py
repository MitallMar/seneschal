"""Independent static GLB validation, welded edge and silhouette measurements."""
from run import root, old, read, sha, save
from PIL import Image
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import json, struct, sys

def inspect(path,meta):
    with path.open("rb") as f:
        assert struct.unpack("<4sII",f.read(12))==(b"glTF",2,path.stat().st_size)
        n,t=struct.unpack("<I4s",f.read(8))
        assert t==b"JSON"
        j=json.loads(f.read(n))
        n,t=struct.unpack("<I4s",f.read(8))
        assert t==b"BIN\0"
        buf=f.read(n)
    prim,=j["meshes"][0]["primitives"]
    def array(a,k):
        acc=j["accessors"][a]
        view=j["bufferViews"][acc["bufferView"]]
        dtype={5126:"<f4",5125:"<u4",5123:"<u2"}[acc["componentType"]]
        assert view.get("byteStride",0)==0
        return np.frombuffer(buf,dtype,acc["count"]*k,view.get("byteOffset",0)+acc.get("byteOffset",0))
    v=array(prim["attributes"]["POSITION"],3).reshape(-1,3)
    f=array(prim["indices"],1).reshape(-1,3)
    assert np.isfinite(v).all() and f.max()<len(v) and len(f)==meta["triangles"]
    assert np.allclose(np.ptp(v,axis=0)[[0,2,1]],meta["extent"],atol=1e-5)
    pts,index=np.unique(v,axis=0,return_inverse=True)
    faces=index.ravel()[f]
    edges=np.vstack([faces[:,[k,(k+1)%3]] for k in range(3)])
    edges.sort(axis=1)
    _,counts=np.unique(edges[:,0]*np.int64(len(pts))+edges[:,1],return_counts=True)
    mat=coo_matrix((np.ones(len(edges),dtype=np.int8),edges.T),shape=(len(pts),len(pts)))
    _,labels=connected_components(mat,directed=False)
    sizes=np.bincount(labels[faces[:,0]])
    return dict(triangles=len(f),components=int((sizes>0).sum()),outside=int(len(f)-sizes.max()),
                open=int((counts==1).sum()),multi=int((counts>2).sum()),uv=meta["uv"])

def compare(i):
    d=root/f"case{i}"
    src=old/d.name
    g=read(d/"generation.json")
    assert sha(d/"model.glb")==g["model"] and sha(src/"model.glb")==g["original"]
    assert sha(d/"graph.json")==g["graph"]
    report=dict(seconds=g["seconds"],iou={})
    a,b=[read(d/x/"mesh.json") for x in ("before","after")]
    for field in ("axes","ortho","camera_center","blender"): assert a[field]==b[field]
    for phase,path,meta in [("before",src,a),("after",d,b)]:
        report[phase]=inspect(path/"model.glb",meta)
    for view in a["axes"]:
        x,y=[np.asarray(Image.open(d/p/(view+".png")).getchannel("A"))>127 for p in ("before","after")]
        for m in (x,y):
            assert m.any() and not m[[0,-1]].any() and not m[:,[0,-1]].any()
        report["iou"][view]=round(float((x&y).sum()/(x|y).sum())*100,2)
    save(d/"metrics.json",report)
    print(i,report,flush=True)
if __name__=="__main__":
    for i in map(int,sys.argv[1:]): compare(i)
