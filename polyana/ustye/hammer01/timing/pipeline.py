"""Paired end-to-end trials with the actual UV, two finishes, GLB and .blend stage.
No intermediate GLB export or import in the native Blender path.
"""
from pathlib import Path
import sys,time,json,math,statistics,contextlib,shutil
import bpy,numpy as np
src=Path(__file__).parent.resolve()
sys.path[:0]=[str(src),str(src.parent),str(src.parent/'finish')]
import forge,native,finish
raw_read=finish.read_parts
raw_world=finish.world_triangles

def model_triangles(obs):
    all_faces=[]
    for o in obs:
        verts=np.array([(v.co.x,v.co.z,-v.co.y) for v in o.data.vertices])
        all_faces.append(verts[np.array([p.vertices[:] for p in o.data.polygons])])
    return np.concatenate(all_faces)
def build_pair(root,key,mode,write=True):
    path=root/(key+'-'+mode)
    path.mkdir(exist_ok=True,parents=True)
    spec=forge.recipe(key)
    (path/'recipe.json').write_text(json.dumps(spec))
    clock={'mesh':0.,'handoff':0.}
    direct={}
    def read(path,group,lod):
        t=time.perf_counter()
        if mode=='sc':
            obs=raw_read(path,group,lod)
            clock['handoff']+=time.perf_counter()-t
        else:
            obs=native.build(forge,spec,bool(lod),group)
            clock['mesh']+=time.perf_counter()-t
            t=time.perf_counter()
            for ob in obs:
                kind=ob.name.split('_')[0]
                ob.name=ob.name+lod+'.base'
                mesh=ob.data
                mesh.materials.clear()  # evaluated boolean can add an empty slot
                for f in mesh.polygons:f.use_smooth=True
                mesh.set_sharp_from_angle(angle=math.radians(34 if kind in ('Steel','Edge','Inlay') else 49))
                mesh.uv_layers.new(name='Surface')
            bpy.context.view_layer.update()
            clock['handoff']+=time.perf_counter()-t
            direct[path]=obs
        return obs
    def world(path):
        return model_triangles(direct[path]) if path in direct else raw_world(path)
    finish.read_parts=read;finish.world_triangles=world
    try:
        start=time.perf_counter()
        if mode=='sc':
            for low in (False,True):
                name='raw'+('_lod' if low else '')
                f=path/(name+'.sculta')
                f.write_text(forge.Hammer(spec,low).build(),encoding='utf-8',newline='\n')
                p=forge.subprocess.run([forge.SC,'eval','--strict','--scene','--out',path/(name+'.glb'),f],capture_output=True)
                if p.returncode:raise ValueError(p.stderr[:300])
            clock['mesh']+=time.perf_counter()-start
        if write:
            finish.finish(path,path/'ready')
        else:
            for lod in ('','_lod'):
                obs=read(path/('raw'+lod+'.glb'),bpy.context.scene.collection,lod)
                for ob in obs:
                    m=ob.data;bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(m)
        clock['total']=time.perf_counter()-start
        return {k:round(v*1000,3) for k,v in clock.items()}
    finally:finish.read_parts=raw_read;finish.world_triangles=raw_world
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];root=Path(args[0]);n=int(args[1])
    root.mkdir(exist_ok=False,parents=True)
    rows=[]
    for i in range(n+1):
        for key in (('brus','svod2') if i%2==0 else ('svod2','brus')):
            for m in (('sc','bl') if (key=='brus')==(i%2==0) else ('bl','sc')):
                clock=build_pair(root,key,m)
                row=dict(item=key,mode=m,index=i,**clock);rows.append(row)
                print('TIME',i,key,m,clock,flush=True)
                (root/'paired.json').write_text(json.dumps(rows,indent=2))
    print('COMPARE_OK',len(rows))
