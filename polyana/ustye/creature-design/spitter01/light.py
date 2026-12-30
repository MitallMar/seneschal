"""Orthographic inspection, neutral light. No game code."""
from pathlib import Path
import math,sys,bpy
from mathutils import Vector
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from model import *
def device(s):
    s.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX';prefs.refresh_devices()
        for d in prefs.devices:d.use=(d.type=='OPTIX')
        if any(d.use for d in prefs.devices):s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
    except Exception:pass
def aim(s,azimuth=36,elevation=19,span=2.15,focus=(0,-.08,.715)):
    a,t=map(radians,(azimuth,elevation))
    eye=Vector((cos(t)*sin(a),-cos(t)*cos(a),sin(t)))
    c=s.camera
    c.rotation_euler=eye.to_track_quat('Z','Y').to_euler()
    c.location=Vector(focus)+eye*6
    c.data.ortho_scale=span
def lighting(s,res=824,samples=10):
    device(s)
    s.render.resolution_x=s.render.resolution_y=res;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.render.image_settings.compression=15
    s.render.film_transparent=True
    s.render.use_persistent_data=True
    s.cycles.samples=samples;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2
    s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=False
    s.cycles.use_animated_seed=False
    s.cycles.seed=15
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new("Atrium");s.world=w
    w.color=(.28,.27,.25)
    coll=bpy.data.collections.new('Studio | no export')
    s.collection.children.link(coll)
    def create(name,dt):
        ob=bpy.data.objects.new(name,dt)
        coll.objects.link(ob)
        return ob
    s.camera=create('Plate',bpy.data.cameras.new('Plate'))
    s.camera.data.type='ORTHO'
    aim(s)
    def lamp(name,eye,energy,colour,angle):
        lt=bpy.data.lights.new(name,'SUN')
        lt.energy=energy;lt.angle=angle;lt.color=colour
        ob=create(name,lt)
        ob.rotation_euler=(-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        ob.location=eye
    lamp('Key',(-1.6,-2.3,3.8),5.0,(1.,.864,.79),.58)
    lamp('Edge',(1.2,2.4,1.3),4.8,(1.,.81,.61),.65)
    lamp('Fill',(2.4,-1.7,-.5),1.25,(.63,.8,1.),.66)
    lamp('Reflection',(-2.2,-.8,-1.),.35,(1.,.60,.41),.95)
    return coll
def render(s,p):
    s.render.filepath=str(p)
    bpy.ops.render.render(write_still=True)
def pose_board(root,out,full=False):
    s,rig,parts,o=assemble(root,not full)
    for k,obj in o.items():
        if k.startswith('Bellows'):obj.data.materials[0].diffuse_color=(.42,.03,.046,1)
    lighting(s,640)
    out.mkdir(exist_ok=False)
    for desc,name,f,az,el in [('rest','Idle',0,36,19),('front','Idle',0,0,9),('aim','Spit',86,36,19),
                ('side','SpitLeft',90,90,8),('top','SpitRight',91,25,49),('low','Wilt',160,36,19)]:
        aim(s,az,el)
        set_pose(rig,pose(name,f));bpy.context.view_layer.update()
        render(s,out/(desc+'.png'))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    pose_board(Path(args[0]),Path(args[0])/args[1],len(args)>2)
