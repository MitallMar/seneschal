"""Read the deformed shell from a saved scene. No edits to the asset."""
import bpy,sys,json,time,math,hashlib
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from spine import CLIPS,N,STEP,RATE,H,PAD
from form import joint

def coords(mesh):
    a=np.empty(3*len(mesh.vertices),np.float32)
    mesh.vertices.foreach_get('co',a)
    return a.reshape(-1,3)
def faces(mesh):
    mesh.calc_loop_triangles()
    a=np.empty(3*len(mesh.loop_triangles),np.int32)
    mesh.loop_triangles.foreach_get('vertices',a)
    return a.reshape(-1,3).tolist()

def main(out,fast):
    scene=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    rig=bpy.data.objects['PetlyaRig'];ob=bpy.data.objects['Petlya']
    parts=json.loads(ob['sections'])
    tv=faces(ob.data); neigh=[]
    trstart,trend,n=parts['trunk']
    def geom(ob):
        m=ob.evaluated_get(dg).data
        return BVHTree.FromPolygons(coords(m).tolist(),faces(m),all_triangles=True)
    gauges={o.name:geom(o) for o in bpy.data.collections['Gauge | two shins'].objects}
    rock=geom(bpy.data.objects['Grip ledge'])
    slab=geom(bpy.data.objects['Lower shale'])
    boxes={}
    for o in bpy.data.collections['Gauge | two shins'].objects:
        a=coords(o.data);boxes[o.name]=(a.min(axis=0),a.max(axis=0))
    def section(i):
        for k,(a,b,_) in parts.items():
            if a<=i<b:return k
    def chart(v,i):
        sec=section(i)
        return sec if sec!='trunk' else 'ring%d'%(i//n)
    data={}; clock=time.monotonic()
    for clip,count in CLIPS.items():
        rig.animation_data.action=bpy.data.actions[clip]
        lows={};counts={};samples=[]
        def record(key,value):
            counts[key]=counts.get(key,0)+1
            if key not in lows or value<lows[key][0]:
                lows[key]=[round(float(value),9),int(frame)]
        first=None;last=None
        frames=range(count+1) if not fast else sorted(set([0,count,19,65,84,101,110,115,130,142,146,153,159,165]+([183,200,220,227,233,238,251,284] if count>=290 else [])))
        for frame in frames:
            scene.frame_set(frame+1)
            p=coords(ob.evaluated_get(dg).data)
            assert np.isfinite(p).all()
            b=rig.evaluated_get(dg).pose.bones
            axis=np.array([b[joint(i)].head[:] for i in range(N+1)])
            record('floor',p[:,2].min())
            if not fast and frame%6==0:
                target=out/'surfaces'
                target.mkdir(exist_ok=True)
                np.save(target/f'{clip}_{frame:03}.npy',p)
            record('negative_max_link_error',-abs(np.linalg.norm(np.diff(axis,axis=0),axis=1)-STEP).max())
            record('negative_max_anchor_motion',-np.linalg.norm(axis[0]-PAD))
            if first is None:first=p
            if last is not None:
                record('negative_peak_m_per_s',-np.linalg.norm(p-last,axis=-1).max()*RATE/(frame-prev))
            last=p;prev=frame
            record('negative_max_hook_motion',-np.abs(p[parts['pad'][0]:]-first[parts['pad'][0]:]).max())
            body=BVHTree.FromPolygons(p.tolist(),tv,all_triangles=True)
            at_rock=body.overlap(rock)
            if body.overlap(slab):record("lower-shale",-len(body.overlap(slab)))
            anchor={}
            for a,_ in at_rock:
                sec=section(tv[a][0]);anchor[sec]=anchor.get(sec,0)+1
            for k,v in anchor.items():record('stone:'+k,-v)
            if frame==0:
                for k,(i,j,_) in parts.items():
                    if k.startswith('hook') or k=='pad':
                        record('stone-gap:'+k,min(rock.find_nearest(Vector(u))[3] for u in p[i:j]))
            for k,tree in gauges.items():
                lo,hi=boxes[k]
                if not np.any(np.all((p>=lo-.005)&(p<=hi+.005),axis=1)):continue
                hits=body.overlap(tree)
                if hits:record('gauge:'+k,-len(hits))
            # The near-contact figures are vertex-to-surface distances, not penetration depths.
            for s in [-1,1]:
                d=np.linalg.norm(p[:trend,:2]-[s*H,0],axis=1)
                record('target-axis:'+str(s),d.min())
                idx=np.where(d<.09)[0]
                close=1.
                if len(idx):
                    for k,tree in gauges.items():
                        lo,hi=boxes[k]
                        sel=idx[np.all((p[idx]>=lo-.012)&(p[idx]<=hi+.012),axis=1)]
                        for m in sel:
                            hit=tree.find_nearest(Vector(p[m]),min(.015,close))
                            if hit[0]!=None:close=hit[3]
                if close<1:record('sample-gap:'+str(s),close)
            # Ignore intentional unions between components within each socket and hand.
            touching={}
            for a,k in body.overlap(body):
                if a>=k:continue
                ia=tv[a];ib=tv[k]
                if not set(ia).isdisjoint(ib):continue
                ta=section(ia[0]);tb=section(ib[0])
                if ta==tb: key='fold:'+ta
                elif ta=='trunk' or tb=='trunk':
                    ring=(ia[0] if ta=='trunk' else ib[0])//n
                    other=tb if ta=='trunk' else ta
                    if (other.startswith('socket') and ring>=trend//n-24) or (other in list(parts)[5:] and ring<22):continue
                    key='cross:'+other+':'+str(ring)
                elif ta.startswith('jaw') and tb.startswith('jaw'):key='horns'
                elif ta.startswith('jaw') and tb.startswith('socket') and ta[-1]!=tb[-1]: key='jaw-socket'
                else:continue
                touching[key]=touching.get(key,0)+1
            for k,v in touching.items():record(k,-v)
            if frame%15==0 or frame==count:
                samples.append([frame,*np.round(axis[-1],5).tolist(),float(p[:trend,2].min())])
        record('negative_loop_seam',-np.abs(last-first).max())
        data[clip]=dict(extrema=lows,counts=counts,samples=samples,frames=len(frames))
        print(clip,'CHECK',json.dumps(lows),flush=True)
    report={'blend_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'actions':data,
            'seconds':time.monotonic()-clock,'fast':fast}
    (out/('quick.json' if fast else 'surface.json')).write_text(json.dumps(report,indent=2))
if __name__=='__main__':main(Path(sys.argv[-2]),sys.argv[-1]=='quick')
