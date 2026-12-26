"""Blender. Wrist frame and radial measurements of the frozen reference GLBs, in mm."""
import sys,math,json,bpy
from pathlib import Path
import numpy as np
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree as Tree
def rot(d,k):return M.Rotation(math.radians(d),3,k)
hand={-1:(V((-368,-306,1072)),rot(-32,'Y')@rot(22,'X')),
       1:(V((311,-356,1226)),rot(19,'Z')@rot(4,'X'))}
def bones(s,nude=False):
    if nude:
        return V((s*434,22,948)),V((s*298,55,1190))
    h,r=hand[s]
    return h+r@V((s*22,95,1)),V((s*271,6,1130 if s<0 else 1153))
def frame(s,w,e):
    z=(e-w).normalized()
    y=(V((-s,0,0))-z*(-s*z.x)).normalized()
    x=s*y.cross(z)
    return M((x,y,z)).transposed()
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=False)
    return {o.name:o for o in bpy.context.selected_objects if o.type=='MESH'}
def surface(o):
    return [1000*(o.matrix_world@v.co) for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]
def to_local(geo,m,w):
    vs,fs=geo
    a=m.transposed()
    return [a@(v-w) for v in vs],fs
def slices(mesh):
    tree=Tree.FromPolygons(*mesh)
    rows=[]
    for z in range(0,231,5):
        row=[]
        for t in range(0,360,3):
            r=math.radians(t)
            q=V((math.sin(r),-math.cos(r),0))
            hit=tree.ray_cast(V((0,0,z))+q*85,-q,75)
            row.append(round(85-hit[3],3) if hit[0] is not None else None)
        rows.append(row)
    return rows
def raw(base):
    obj=next(iter(load(base/'Tripo03/GLB/human_m_p2.glb').values()))
    ob=obj.matrix_world
    obj.matrix_world=M.Rotation(-math.pi/2,4,'Z')@M.Scale(1.75/.9995,4)@ob
    bpy.context.view_layer.update()
    return obj
def run(w):
    base=w/'selected/base'
    report={}
    for name in ['skin','near','far']:
        if name=='skin':meshes={'p2':surface(raw(base))}
        else:meshes={k:surface(o) for k,o in load(base/f'Hammer01/figure/{name}.glb').items() if k in ('E37','Base','E11')}
        for s in [-1,1]:
            wrist,e=bones(s,name=='skin')
            m=frame(s,wrist,e)
            print('BR_FRAME',name,s,'wrist',np.round(list(wrist),1),'elbow',list(e),'distance',round((e-wrist).length,2))
            row=dict(wrist=list(wrist),elbow=list(e),matrix=np.array(m).tolist(),step_z=5,step_angle=3)
            for k,mesh in meshes.items():
                local=to_local(mesh,m,wrist)
                if k=='E11':
                    print("BR_SHIELD",s,np.round(np.array(local[0]).max(axis=0),1))
                    continue
                a=row[k]=slices(local)
                if k=='Base':continue
                for i in range(2,len(a),4):
                    arr=np.array(a[i],float)
                    print('BR_SEC',i*5,np.round([np.nanmin(arr),np.nanmean(arr),np.nanmax(arr)],1),'offset',np.round([(arr[30]-arr[90])/2,(arr[60]-arr[0])/2],1),'miss',np.isnan(arr).sum())
            report[name+str(s)]=row
    (w/'profiles.json').write_text(json.dumps(report),encoding='utf8')
if __name__=='__main__':run(Path(sys.argv[-1]))
