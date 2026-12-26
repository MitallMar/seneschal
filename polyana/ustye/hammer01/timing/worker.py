"""Each observation is for both detail levels. Time assembly and GLB export separately."""
from pathlib import Path
import sys,time,json,statistics,os
import bpy
src=Path(__file__).parent.resolve()
sys.path[:0]=[str(src),str(src.parent),str(src.parent/'finish')]
import forge,native
def clear():
    for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
    for m in list(bpy.data.meshes):
        if m.users==0:bpy.data.meshes.remove(m)
def run(key,root,write=True):
    vals=[]
    for low in (False,True):
        clear()
        start=time.perf_counter_ns()
        obs=native.build(forge,forge.recipe(key),low,bpy.context.scene.collection)
        built=time.perf_counter_ns()
        if write:
            dest=root/(key+('_lod' if low else '')+'.glb')
            bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_normals=True,export_yup=True,export_animations=False,export_materials='NONE',export_texcoords=False,export_cameras=False,export_lights=False)
        end=time.perf_counter_ns()
        vals.append(dict(build=(built-start)/1e6,export=(end-built)/1e6,tris=sum(len(o.data.polygons) for o in obs),parts=len(obs)))
    return {k:sum(v[k] for v in vals) for k in vals[0]}
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];root=Path(args[0]);root.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows=[]
    for i in range(int(args[1])):
        for key in args[2:] if i%2==0 else args[2:][::-1]:
            row=dict(key=key,index=i,**run(key,root))
            print('PAIR',row,flush=True)
            rows.append(row)
    (root/'times.json').write_text(json.dumps(rows,indent=2))
    print('NATIVE_OK')
