"""Check geometry, key cadence, weights and two independent pose transfers before scoring motion."""
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from .actions import B2G, UP, path, rotate
from .gltf import GLB, homogeneous
from .io_core import read, require

C = np.eye(4)
C[:3,:3]=B2G


def peak_len(a):
    return float(np.linalg.norm(a,axis=-1).max())


def peak_angle(r,s):
    m = r@np.swapaxes(s,-2,-1)
    return float(np.rad2deg(Rotation.from_matrix(m.reshape(-1,3,3)).magnitude().max()))


def triangle_set(tri):
    return Counter(map(tuple,np.sort(tri,axis=-1)))


def weight_matrix(joints, weights, count):
    m = np.zeros((len(weights),count))
    require(joints.min()>=0 and joints.max()<count and np.isfinite(weights).all() and weights.min()>=0 and
            np.max(abs(weights.sum(1)-1))<3.2e-5, "invalid weights")
    for j,w in zip(joints.T, weights.T):
        m[np.arange(len(m)),j]+=w
    return m


def parse(out, names):
    book=read(out/"samples.json")
    require(book["joints"]==names,"Godot bone order")
    nv,nt,nb=book["vertices"],book["triangles"],len(names)
    data=np.fromfile(out/"samples.bin",dtype="<f4")
    geo=data[:13*nv].reshape(nv,13).astype(float)
    require(np.isfinite(geo).all(),"non-finite Godot geometry")
    end=nv*13+3*nt
    faces=data[13*nv:end].view("<i4").reshape(nt,3)
    require(faces.min()>=0 and faces.max()<nv and len(np.unique(faces))==nv,"Godot triangle coverage")
    raw=data[end:].reshape(-1,4,3).transpose(0,2,1)
    require(np.isfinite(raw).all(), "Godot pose finite")
    matrices=homogeneous(raw[:,:,:3],raw[:,:,3])
    poses={}
    i=nb
    for name,row in book["clips"].items():
        n=row["n"]*(nb+1)
        poses[name]=matrices[i:i+n].reshape(row["n"],nb+1,4,4)
        i+=n
    require(i==len(matrices), "binary frame count")
    return book, geo, faces, matrices[:nb], poses


def inspect(src, glb, out):
    meta=read(src/"plan.json")
    spec=meta["spec"]
    limits=spec["limits"]
    hz=spec["rate"]["measure"]
    stride=hz//spec["rate"]["bake"]
    source=dict(np.load(src/"mesh.npz"))
    poses=dict(np.load(src/"poses.npz"))
    names=list(meta["bones"])
    n=len(names)
    g=GLB(glb)
    info,geo,faces,inv,record=parse(out,names)
    require(set(names)==set(g.names),"bone names")
    order=[g.names.index(x) for x in names]
    for k,j in zip(names,order):
        parent=g.names[g.parent[j]] if g.parent[j]>=0 else None
        require(parent==meta["bones"][k]["parent"],"rig parenting")
    require(np.max(np.abs(g.bind[order]-inv))<1e-6 and np.max(np.abs(g.forward()@g.bind-np.eye(4)))<5e-6,"bind transfer")
    p,j,w,q=g.geometry()
    require(len(p)==len(geo) and len(faces)==len(q)==meta["measure"]["triangles"],"mesh totals")
    primitive,=g.doc["meshes"][0]["primitives"]
    uv=g.array(primitive["attributes"]["TEXCOORD_0"])
    require((uv>=0).all() and (uv<=1).all(),"UV range")
    err,match=cKDTree(np.c_[p,uv]).query(geo[:,:5])
    require(err.max()<1e-5 and len(np.unique(match))==len(p),"Godot position/UV transfer")
    require(triangle_set(match[faces])==triangle_set(q),"topology transfer")
    # Godot may reorder vertices, split UV seams, reorder joints and quantize weights.
    weights=weight_matrix(geo[:,5:9].astype(int),geo[:,9:],n)
    w0=weight_matrix(j,w,n)[:,order]
    werr=float(abs(weights-w0[match]).max())
    require(werr<3.2e-5, "Godot weight transfer")
    verts=geo[:,:3]@B2G
    err,original=cKDTree(source["vertices"]).query(verts)
    require(err.max()<1e-6 and len(np.unique(original))==len(source["vertices"]), "native point coverage")
    require(abs(w0[match]-source["weights"][original]).max()<2e-6, "GLB weights vs plan")
    attrs=primitive["attributes"]
    normal=g.array(attrs["NORMAL"])
    require(abs(np.linalg.norm(normal,axis=1)-1.).max()<.001,"normal length")
    area=np.linalg.norm(np.cross(verts[faces[:,1]]-verts[faces[:,0]],verts[faces[:,2]]-verts[faces[:,0]]),axis=1)/2
    require(area.min()>1e-10,"zero area")
    tex=info["maps"]
    require(len(g.doc["images"])==3 and len(tex)==1 and tex[0][1:]==[spec["look"]["side"]]*3,"texture transfer")
    require(set(meta["clips"])==set(info["clips"])==set(poses)==set(g.clips),"clip selection")
    result={"vertices":len(geo),"native_vertices":len(source["vertices"]),"triangles":len(q),"joints":n,
            "weight_error":werr,"min_area_mm2":float(area.min()*1e6),"tracks":0,"keys":0,
            "import_mm":0.,"import_deg":0.,"bake_mm":0.,"bake_deg":0.,"samples":0}
    clips={}
    for name,row in meta["clips"].items():
        c=info["clips"][name]
        nframes=row["frames"]
        grid=np.arange(nframes+1)/spec["rate"]["bake"]
        require(c["n"]==nframes*stride+1==len(row["root"]) and abs(c["duration"]-grid[-1])<2e-5,"sample rate "+name)
        tracks=c["tracks"]
        require({(s.split(":")[-1],ty) for s,ty,count,end in tracks}=={(k,ty) for k in names for ty in (1,2,3)}
                and len(tracks)==3*n and all(count==nframes+1 and abs(end-grid[-1])<2e-5 for _,_,count,end in tracks),
                "Godot key transfer "+name)
        require(len(g.clips[name]["channels"])==3*n and all(
            len(g.array(s["input"]))==len(grid) and np.max(abs(g.array(s["input"])[:,0]-grid))<1e-6
            for s in g.clips[name]["samplers"]), "GLB key rate "+name)
        result["tracks"]+=len(tracks)
        result["keys"]+=sum(x[2] for x in tracks)
        result["samples"]+=c["n"]
        t=np.arange(c["n"])/hz
        matrix=record[name]
        route=matrix[:,0]
        source_root=np.array(row["root"])
        requested=homogeneous(rotate([0.,1.,0.],source_root[:,2]),np.c_[source_root[:,0],t*0,source_root[:,1]])
        require(np.max(abs(route-requested))<2e-6,"external path "+name)
        gd=matrix[:,1:]
        gt=g.forward(name,t)[:,order]
        require(np.max(abs(np.linalg.det(gd[...,:3,:3])-1))<1e-5,"rig scale "+name)
        d=C.T@(gd@inv)@C
        expected=poses[name]
        for kind,a,b in [("import",gd,gt),("bake",d[::stride],expected)]:
            mm=peak_len(a[...,:3,3]-b[...,:3,3])*1000
            deg=peak_angle(a[...,:3,:3],b[...,:3,:3])
            require(mm<=limits["transfer_mm"] and deg<=limits["transfer_deg"], f"{name} {kind} {mm} mm {deg} deg")
            result[kind+"_mm"]=max(result[kind+"_mm"],mm)
            result[kind+"_deg"]=max(result[kind+"_deg"],deg)
        clips[name]=(t,d,C.T@route@C)
    return meta,result,verts,weights,faces,original,clips
