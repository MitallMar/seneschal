"""Blender diagnostic sheet, side-lit clay. Each column has identical scale."""
import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sac import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def bvh_hits(x,faces):
    tree=BVHTree.FromPolygons(x.tolist(),faces,all_triangles=False)
    return [(u,v) for u,v in tree.overlap(tree) if u<v and not set(faces[u]).intersection(faces[v])]
def device(s):
    s.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:d.use=(d.type=='OPTIX')
        if any(d.use for d in prefs.devices):s.cycles.device='GPU'
    except Exception:pass
def run():
    args=sys.argv[sys.argv.index('--')+1:]
    root=Path(args[0]); trials=args[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    frames=[0,147,162,171,186,211]
    for row,run in enumerate(trials):
        ar=np.load(root/run/'solution.npz') if run!='A' else dict(n=56,m=23,xyz=manual(56,23))
        n,m=int(ar['n']),int(ar['m'])
        fs=face_list(n,m)
        for i,f in enumerate(frames):
            x=ar['xyz'][f].astype(float)
            print(run,f,'self',len(bvh_hits(x,fs)),'behind',round(float((x[:n*m]@D).min()),5))
            ob=as_mesh(run+str(f),x,fs)
            ob.location=(.55*(i-2.5)-.14,0,.14+.55*((len(trials)-row-1)-(len(trials)-1)*.5))
            md=ob.modifiers.new('Smooth','SUBSURF')
            md.render_levels=2
    cam=bpy.data.cameras.new('front')
    s.camera=bpy.data.objects.new('front',cam)
    bpy.context.collection.objects.link(s.camera)
    s.camera.location=(0,-6,0)
    s.camera.rotation_euler=(pi*.5,0,0)
    cam.type='ORTHO'; cam.ortho_scale=.55*len(frames)
    sun=bpy.data.lights.new('Sun','SUN')
    sun.energy=5;sun.angle=.4
    light=bpy.data.objects.new('Sun',sun)
    bpy.context.collection.objects.link(light)
    light.rotation_euler=Vector((.4,.46,-.9)).to_track_quat('-Z','Y').to_euler()
    world=bpy.data.worlds.new('ambient');s.world=world
    world.color=(.24,.24,.25)
    device(s)
    s.cycles.samples=6;s.cycles.max_bounces=2
    s.cycles.use_denoising=True
    s.render.resolution_percentage=100
    s.render.resolution_x=280*len(frames)
    s.render.resolution_y=280*len(trials)
    s.render.filepath=str(root/('_'.join(trials)+'.png'))
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':run()
