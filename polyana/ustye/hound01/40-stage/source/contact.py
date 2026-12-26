"""Check actual Godot triangles against the shield in Blender's BVH at 240 Hz."""
from pathlib import Path
import sys,struct,json
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from ground import read_skin,np
from mathutils.bvhtree import BVHTree

def geometry(path):
    buf=(path/"shield.bin").read_bytes()
    n=struct.unpack_from("<I",buf,0)[0]
    shield=np.frombuffer(buf,"<f4",n*3,4).reshape(-1,3)
    off=n*12+4
    k=struct.unpack_from("<I",buf,off)[0]
    faces=np.frombuffer(buf,"<i4",k,off+4).reshape(-1,3)
    xform=np.frombuffer(buf,"<f4",offset=off+4+4*k).reshape(-1,4,3)
    return shield,faces,xform

def check(poses,run):
    m,mat,markers,rest,basis=read_skin(poses)
    shield,faces,xf=geometry(run)
    assert m["hz"]==240 and len(m["parts"])==1
    assert faces.max()+1==len(rest)
    ft=np.arange(len(shield)).reshape(-1,3).tolist()
    results={}
    contact_gap={}
    q=0
    for key in ["strike","miss"]:
        start,n=m["clips"][key]
        impacts=[]
        for i in range(n):
            x=xf[q]
            q+=1
            plate=shield@x[:3]+x[3]
            body=basis@mat[start+i]
            inside=((body<=plate.max(0)+.03)&(body>=plate.min(0)-.03)).all(1)
            if not inside.any(): continue
            subset=faces[inside[faces].any(1)]
            if not len(subset): continue
            ids,idx=np.unique(subset.flatten(),return_inverse=True)
            a=BVHTree.FromPolygons(body[ids].tolist(),idx.reshape(-1,3).tolist(),all_triangles=True)
            b=BVHTree.FromPolygons(plate.tolist(),ft,all_triangles=True)
            overlap=a.overlap(b)
            if i==68:
                # Closest sampled canine vertex at the actual event. Vertex distance
                # is an upper bound on the gap, triangle overlap is checked separately.
                loc=rest[ids]
                mask=(loc[:,1]<.65)&(loc[:,1]>.577)&(loc[:,2]<-.965)&(loc[:,0]<-.033)
                candidates=body[ids[mask]]
                if key=='strike' and not len(candidates):raise ValueError('Missing canine')
                contact_gap[key]=float(min([b.find_nearest(v)[3] for v in candidates],default=float('inf'))*1000.)
            if overlap:
                affected=np.unique(subset[np.array(overlap)[:,0]])
                r=rest[affected]
                group={'tick':i/4,'pairs':len(overlap),'rest_low':np.round(r.min(0),4).tolist(),
                       'rest_high':np.round(r.max(0),4).tolist()}
                # How far back, along the direction of charge, does the shield
                # have to move for the surfaces to separate at this instant?
                near,far=0.,.10
                last=overlap
                for _ in range(13):
                    mid=(near+far)/2
                    tmp=plate.copy()
                    tmp[:,2]-=mid
                    plate_test=BVHTree.FromPolygons(tmp.tolist(),ft,all_triangles=True)
                    touch=a.overlap(plate_test)
                    if touch:
                        near=mid
                        last=touch
                    else:far=mid
                group["release_mm"]=round(far*1000.,4)
                group["last_face"]=rest[subset[last[0][0]]].tolist()
                print("  release",group["release_mm"],"mm, at",np.round(group["last_face"],4))
                if len(last)<50:
                    for hit,shield_face in last:
                        indices=subset[hit]
                        p=body[indices]
                        f=plate[ft[shield_face]].copy()
                        f[:,2]-=near
                        from mathutils.geometry import intersect_ray_tri
                        from mathutils import Vector
                        for tri,opt in [(p,f),(f,p)]:
                            for q1,q2 in zip(tri,np.roll(tri,1,axis=0)):
                                x=intersect_ray_tri(*map(Vector,opt),Vector(q2-q1),Vector(q1),True)
                                if x is None or (x-Vector(q1)).length>np.linalg.norm(q2-q1)+.000001:continue
                                w=np.linalg.lstsq(np.column_stack((p,np.ones(3))).T,np.r_[np.array(x),1],rcond=None)[0]
                                group["point"]=(w@rest[indices]).tolist()
                                break
                            if "point" in group:break
                        if "point" in group:break
                    print('  point',group.get('point'))
                impacts.append(group)
        results[key]=impacts
        print("CONTACT",key,"rough interval",[(it['tick'],it['pairs']) for it in impacts[:7]],"samples",len(impacts))
        if impacts:
            worst=max(impacts,key=lambda v:v['pairs'])
            print("  worst",worst['tick'],np.round(worst['rest_low'],4),np.round(worst['rest_high'],4))
    assert q==len(xf)
    results['vertex_gap_mm']=contact_gap
    print('  vertex clearance',contact_gap)
    if len(results['miss']) or any(abs(x['tick']-17)>.001 or x['release_mm']>1. for x in results['strike']):
        raise ValueError('Unexpected intersection')
    if contact_gap.get('strike',99)>5 and not results['strike']:raise ValueError('No contact')
    (run/"overlap.json").write_text(json.dumps(results,indent=2))
if __name__=="__main__":
    check(*(Path(v) for v in sys.argv[sys.argv.index("--")+1:]))
