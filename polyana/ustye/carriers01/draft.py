"""Write editable mesh topology, texture baking data and a motion manifest from one rig."""
from pathlib import Path
import sys,bpy,bmesh
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import *
from sculpt import sculpt
import build

def mesh_data(r,mesh,ob,rig,dest):
    me=ob.data
    me.calc_loop_triangles()
    faces=np.array([list(t.vertices) for t in me.loop_triangles])
    corners=np.array([list(t.loops) for t in me.loop_triangles])
    uv=np.array([list(a.uv) for a in me.uv_layers[0].data])
    color=np.array([list(a.color[:3]) for a in me.color_attributes["Pigment"].data])
    patches=[p["label"] for p in mesh.patches]
    assert len(set(patches))==len(patches)
    which=np.full(len(mesh.pts),-1)
    for k,item in enumerate(mesh.patches):
        which[item["point"]:item["point_end"]]=k
    assert which.min()>=0 and np.ptp(which[faces],axis=1).max()==0
    names=list(r.bones)
    assert names==list(rig.data.bones.keys())
    owner=np.array([names.index(next(iter(v))) for v in mesh.weights])
    rest=np.array([np.array(b.matrix_local) for b in rig.data.bones])
    ends=np.array([list(b.tail_local) for b in rig.data.bones])
    parent=np.array([names.index(b.parent.name) if b.parent else -1 for b in rig.data.bones])
    V0=np.array(mesh.pts,dtype=float)
    a,b,c=V0[faces].transpose(1,0,2)
    area=np.linalg.norm(np.cross(a-b,a-c),axis=1)*.5
    assert (area>1e-12).all()
    # Check for self-folds within each individual closed patch.
    defects={}
    for i,part in enumerate(patches):
        ids=np.where(which[faces[:,0]]==i)[0]
        tri=faces[ids]
        offset=int(tri.min())
        tree=BVHTree.FromPolygons(V0[offset:int(tri.max())+1].tolist(),(tri-offset).tolist(),all_triangles=True)
        hits=[(a,b) for a,b in tree.overlap(tree) if a<b and not set(tri[a]).intersection(tri[b])]
        if hits:
            defects[part]=len(hits)
    np.savez_compressed(dest/"shape.npz",names=names,par=parent,base=rest,ends=ends,owner=owner,verts=V0,
            tri=faces,uv=uv[corners],colors=color[corners],patch=which,labels=patches)
    print("GEOMETRY",len(V0),len(faces),len(patches),"self",defects)
    return dict(vertices=len(V0),triangles=len(faces),parts=len(patches),self_folds=defects)

def manifest(r,rig,out):
    info=dict(key=r.id,profile=r.spec,hz=HZ,names=list(r.bones),seams=r.chains(),
              donor=r.donor["ref"],donor_mm=r.source_error,feet={},clips={})
    for key in r.legs:
        bone="tip."+key
        B=rig.data.bones[bone]
        info["feet"][bone]=dict(local=list(B.matrix_local.inverted()@B.tail_local),
                                anchor=list(B.tail_local),phase_offset=r.bias[key])
    for name,n in r.clips.items():
        path=[]
        stay=[]
        poses=[]
        for i in range(4*n+1):
            t=i/(4*n)
            m,phase=r.pose(name,t)
            pos,ang=r.path(name,t)
            path.append([pos.x,pos.z,-pos.y,ang])
            stay.append([j in phase for j in info["feet"]])
            if i%4==0:
                poses.append([np.array(m[k]) for k in r.bones])
        info["clips"][name]=dict(keys=n+1,duration=n/HZ,events=r.events[name],
            path=path,stance=stay)
        np.savez_compressed(out/(name+".npz"),mat=poses)
    write(out/"motion.json",info)
    return info

if __name__=="__main__":
    work,key,rev=sys.argv[-3:]
    folder=Path(work)/key/rev
    folder.mkdir(exist_ok=False,parents=True)
    r=animal(key,Path(work))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=HZ
    scene.unit_settings.system="METRIC"
    rig=build.rig_for(r)
    mesh=sculpt(r)
    ob=mesh.build(rig,folder)
    info=mesh_data(r,mesh,ob,rig,folder)
    write(folder/"shape.json",info)
    manifest(r,rig,folder)
    build.animate(rig,r)
    scene.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            sp=area.spaces.active
            sp.shading.type="SOLID"
            sp.shading.color_type="VERTEX"
            sp.overlay.show_overlays=False
            sp.region_3d.view_distance=4.5
            sp.region_3d.view_location=(0,-.32,.68)
            sp.region_3d.view_rotation=V((1,2,-1)).to_track_quat("-Z","Y")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"base.blend"),compress=True)
    print("DRAFT_OK",r.id,len(r.clips),r.source_error)
