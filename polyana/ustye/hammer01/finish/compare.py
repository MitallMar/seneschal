"""Optional studio check. The four views use the same object origin and camera."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector, Matrix

sys.dont_write_bytecode=True
# Reuse exactly the lights and world from the first series.
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'gear26'/'src'/'arms'))
from shoot import stage


def render(folder, out, resolution, head, samples):
    s=stage(samples)
    nodes=[]
    keys=('steel','special','steel_lod','special_lod')
    for key in keys:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.import_scene.gltf(filepath=str(folder/(key+'.glb')))
        obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
        nodes.append(obj)
    cubes=[v.co for v in nodes[0].data.vertices]
    pivot=Vector((.5*(max(v.x for v in cubes)+min(v.x for v in cubes)),0.,
                  .5*(max(v.z for v in cubes)+min(v.z for v in cubes))))
    if head:
        pivot.z=max(v.z for v in cubes)-.073
        for o in nodes[2:]:
            o.hide_render=True
        nodes=nodes[:2]
    width=.347
    for i,o in enumerate(nodes):
        rot=Matrix.Rotation(math.radians(-18),4,'Z') @ Matrix.Rotation(math.radians(8),4,'X')
        o.matrix_world=Matrix.Translation(((i-(len(nodes)-1)*.5)*width,0,0)) @ rot @ Matrix.Translation(-pivot)
    h=.183 if head else .694
    ratio=width*len(nodes)/h
    s.camera.data.ortho_scale=width*len(nodes)
    s.render.resolution_x=resolution
    s.render.resolution_y=round(resolution/ratio)
    s.render.resolution_percentage=100
    s.render.filepath=str(out)
    s.render.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    folder,out,mode,resolution,samples=sys.argv[sys.argv.index('--')+1:]
    render(Path(folder),Path(out),int(resolution),mode=='head',int(samples))
