"""High-rate sensitivity, real Momentum skinned-mesh readback, preserved controls."""
from pathlib import Path
import struct
import argparse
import sys
import json
import numpy as np
import pymomentum.geometry as geom
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import TARGET, read, dump, verify, k2
from contacts import Body, PairCheck, windows
from rigdata import skin_points
from deliver import METHODS


def load_one(b,c):
    # The standard reader chooses the first animation. Expose one at a time
    # without changing any input arrays or writing another asset.
    a=b.a
    doc=dict(a.doc,animations=[a.clips[c.name]])
    blob=json.dumps(doc,separators=(",",":")).encode()
    blob+=b" "*(-len(blob)%4)
    raw=a.raw+b"\0"*(-len(a.raw)%4)
    content=(struct.pack("<4sIII4s",b"glTF",2,28+len(blob)+len(raw),len(blob),b"JSON")+
             blob+struct.pack("<I4s",len(raw),b"BIN\0")+raw)
    ch,sk,t=geom.Character.load_gltf_with_skel_states_from_bytes(content)
    assert ch.skeleton.joint_names==a.names and sk.shape==(c.n,a.J,8)
    assert max(abs(c.times[::4]-t))<.000002
    q=0.
    for i in range(0,c.n,24):
        src=skin_points(c.keys_g[i:i+24] @ b.inv,b.skin)
        actual=ch.skin_points(sk[i:i+24])[:,b.first]*.01
        q=max(q,float(k2.norm(actual-src).max()*1000*b.scale))
    assert q<.05
    return dict(name=ch.name,joints=a.J,params=ch.parameter_transform.size,
                colliders=len(ch.collision_geometry),keys=c.n,surface_mm=q)


def dense(w,b,name,sub):
    c=b.clip(name)
    native=load_one(b,c)
    poses=b.a.global_poses(c.keys,sub)
    assert np.max(abs(poses[::sub//4]-c.original))<1e-8
    test={}
    for side in "LR":
        pc=PairCheck(w,b,side)
        signals=[]
        for i in range(0,len(poses),64):
            signals.extend(pc.counts(c.points(side,poses[i:i+64])))
        pc.close()
        signals=np.asarray(signals)
        test[side]=dict(episodes=windows(signals>0),ticks=int((signals>0).sum()))
    return dict(rate=b.rate*sub,count=len(poses),tests=test,momentum=native)


def run(w,folder,sub):
    verify(w)
    records={}
    for sp,clipnames in TARGET.items():
        records[sp]={}
        other={}
        for method in METHODS:
            b=Body(folder/method/sp,sp)
            data={}
            for name in clipnames:
                c=b.clip(name)
                entry=dense(w,b,name,sub)
                if method=="scipy":
                    other[name]=c.original
                if method=="momentum":
                    diff=other[name]-c.original
                    entry["max_ab_mm"]=float(max(k2.norm(skin_points(diff[i:i+32] @ b.inv,b.skin)).max()
                                            for i in range(0,len(diff),32))*1000*b.scale)
                data[name]=entry
                print(sp,method,name,[i["ticks"] for i in entry["tests"].values()],
                      round(entry["momentum"]["surface_mm"],5),flush=True)
            records[sp][method]=data
        if sp=="crab":
            b=Body(w/"input"/"approved","crab")
            records[sp]["approved"]={n:dense(w,b,n,4) for n in clipnames}
    verify(w)
    return records


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work",type=Path)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--sub",type=int,default=16)
    args=cli.parse_args()
    assert args.sub>=4 and args.sub%4==0
    dump(args.work/f"extra{args.sub}.json",run(args.work,args.folder,args.sub))
