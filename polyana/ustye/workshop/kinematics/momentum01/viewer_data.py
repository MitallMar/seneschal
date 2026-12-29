"""Embed the actual imported motion and source materials in a file:// comparison."""
from pathlib import Path
import base64
import json
import shutil
import sys
import argparse
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import TARGET, read, dump, HERE
from audit_out import engine_body
from contacts import PairCheck
from deliver import METHODS


def b64(x):
    return base64.b64encode(x).decode("ascii")


def pack(x,fmt="<f4"):
    return b64(np.ascontiguousarray(x,dtype=fmt).tobytes())


def textures(a):
    mat = a.doc["materials"][0]
    def data(i):
        image=a.doc["images"][a.doc["textures"][i]["source"]]
        view=a.doc["bufferViews"][image["bufferView"]]
        start=view.get("byteOffset",0)
        raw=a.raw[start:start+view["byteLength"]]
        return "data:"+image["mimeType"]+";base64,"+b64(raw)
    pbr=mat["pbrMetallicRoughness"]
    return dict(color=data(pbr["baseColorTexture"]["index"]),
                normal=data(mat["normalTexture"]["index"]),
                orm=data(pbr["metallicRoughnessTexture"]["index"]),
                metal=pbr.get("metallicFactor",1.))


def geometry(body):
    a=body.a
    x=a.x
    attr=a.pr["attributes"]
    remap=np.unique(np.column_stack((x, a.ids[:,0])) if not body.dog else x,
                    axis=0,return_inverse=True)[1]
    assert np.array_equal(body.x[remap],a.x)
    label=np.zeros(len(body.x),int)
    for i,side in enumerate("LR"):
        for j,k in enumerate(body.pairs[side]):
            label[body.vid[k]]=1+j+2*i
    mark=label[remap]
    dense=body.weight[remap]
    weights=np.where(a.w>0,np.take_along_axis(dense,a.ids,axis=1),0.)
    assert weights.shape==a.ids.shape and abs(weights-a.w).max()<.00004
    assert abs(weights.sum(1)-1).max()<.0001
    return dict(tex=textures(a),n=a.J,x=pack(x),normal=pack(a.array(attr["NORMAL"])),
                uv=pack(a.array(attr["TEXCOORD_0"])),color=pack(mark,"u1"),
                index=pack(a.f,"<u4"),j=pack(a.ids,"<u2"),w=pack(weights))


def generate(work,folder,three,batch,audit):
    dest=folder/"viewer"
    dest.mkdir(exist_ok=True)
    for orig,file in [("build/three.min.js","three.min.js"),("LICENSE","THREE-LICENSE.txt")]:
        shutil.copyfile(three/orig,dest/file)
    for sp,names in TARGET.items():
        data=dict(clips={})
        for method in METHODS:
            b,meta,poses=engine_body(work,folder,batch,sp,method)
            results=read(work/audit/sp/(method+".json"))
            if method=="original":
                data.update(geometry(b))
            for name in names:
                c=b.clip(name)
                pose=poses[name]
                x=data["clips"].setdefault(name,dict(steps=len(pose),fps=b.rate,
                      seconds=float(c.times[-1]),yaw=c.path[:,2].round(7).tolist(),scale=float(b.scale),
                      anchors=[list(map(int,np.flatnonzero([c.hold[k][i] for k in b.legs]))) for i in range(len(pose))],
                      legs=b.legs,root=c.path[:,:2].round(6).tolist()))
                rec=results["targets"][name]
                matrices=(pose @ b.inv).transpose(0,1,3,2)
                actual={}
                for side in "LR":
                    pair=PairCheck(work,b,side)
                    u,v=c.points(side,pose)
                    counts=pair.counts((u,v))
                    assert np.count_nonzero(counts)==rec["sides"][side]["ticks"]
                    if method=="original":
                        hits={}
                        for tick in np.flatnonzero(counts):
                            rows=pair.hits(u[tick],v[tick])
                            hits[int(tick)]=rows[:,4:].round(5).ravel().tolist()
                        x[side]=hits
                    pair.close()
                    actual[side]=counts.tolist()
                x[method]=dict(frames=pack(matrices),pairs=actual,
                    slip=round(results["clips"][name]["marker"],3),
                    episodes=sum(len(d["episodes"]) for d in rec["sides"].values()))
        file=dest/(sp+".js")
        file.write_text("window.MOTION."+sp+"="+json.dumps(data,separators=(",",":"))+";","utf-8")
        print(sp,file.stat().st_size,flush=True)
    for src,key in [("viewer.html","index.html"),("viewer.js","viewer/viewer.js")]:
        shutil.copyfile(HERE/src,folder/key)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("folder",type=Path)
    cli.add_argument("three",type=Path)
    cli.add_argument("--batch",default="import01")
    cli.add_argument("--audit",default="audit02")
    args=cli.parse_args()
    generate(args.work,args.folder,args.three,args.batch,args.audit)
