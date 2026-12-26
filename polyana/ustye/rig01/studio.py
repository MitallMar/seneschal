"""Unobstructed orthographic renders of the evaluated rig. Never edits the master."""
import bpy,sys,math,json
import numpy as np
from pathlib import Path
from mathutils import Vector as V,Matrix as M
sys.path.insert(0,str(Path(__file__).parent))
from anatomy import Person,SIDES
from motion import CLIPS
def start(path,clay=True,samples=4):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    rig=bpy.data.objects['Fit']
    if clay:
        sc.render.engine='BLENDER_WORKBENCH'
        sh=sc.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl'
        sh.color_type='SINGLE';sh.single_color=(.67,.66,.61)
        sh.show_specular_highlight=True;sh.show_cavity=True;sh.cavity_type='BOTH'
        sh.show_shadows=False;sh.show_object_outline=False
        sh.background_type='WORLD'
        sc.display.render_aa='8'
    else:
        sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True
        sc.cycles.max_bounces=3
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.film_transparent=False
    sc.world=bpy.data.worlds.new('Studio');sc.world.color=(.075,.098,.105) if clay else (.38,.425,.48)
    c=bpy.data.cameras.new('Studio')
    o=bpy.data.objects.new('Studio',c);sc.collection.objects.link(o);sc.camera=o
    c.type='ORTHO'
    return sc,rig
def light(sc,target):
    for ob in list(sc.objects):
        if ob.type=='LIGHT':bpy.data.objects.remove(ob,do_unlink=True)
    for v,e,sz,col in [
            ((-1.6,-1.7,2.4),144,1.3,(1.,.876,.69)),((1.28,-1.35,.42),48,1.15,(.66,.83,1.)),
            ((.95,1.04,1.66),126,1.1,(1.,.78,.56)),((-.55,.9,1.4),53,.8,(.74,.81,1.))]:
        l=bpy.data.lights.new('Softbox','AREA');l.energy=e;l.size=sz;l.color=col
        obj=bpy.data.objects.new('Softbox',l);sc.collection.objects.link(obj)
        obj.location=V(v)+V(target);obj.rotation_euler=(-V(v)).to_track_quat('-Z','Y').to_euler()
def pose(sc,rig,clip,f):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=M.Identity(4)
    if clip:
        a=bpy.data.actions[clip]
        rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0]
    sc.frame_end=round(a.frame_range[1]) if clip else 160
    sc.frame_set(f)
    bpy.context.view_layer.update()
def camera(sc,target,angle,pitch,scale,width,height,roll=0):
    c=sc.camera
    a,b=math.radians(angle),math.radians(pitch)
    r=V((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))
    c.matrix_world=M.Translation(V(target)+r*4)@(-r).to_track_quat('-Z','Y').to_matrix().to_4x4()@M.Rotation(math.radians(roll),4,'Z')
    c.data.ortho_scale=scale
    sc.render.resolution_x=width;sc.render.resolution_y=height
    bpy.context.view_layer.update()
    return dict(matrix=np.array(c.matrix_world).tolist(),projection=np.array(c.calc_matrix_camera(
        bpy.context.evaluated_depsgraph_get(),x=width,y=height)).tolist(),
        size=[width,height],scale=scale,angle=angle,pitch=pitch,roll=roll,target=list(target))
def shoot(sc,path,meta,**other):
    sc.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    path.with_suffix('.json').write_text(json.dumps({**meta,**other,'frame':sc.frame_current,'engine':sc.render.engine},indent=1))
def review(d,out,plan):
    sc,rig=start(d/'master.blend')
    out.mkdir(exist_ok=True,parents=True)
    for clip,f,crop,a,el in plan:
        pose(sc,rig,clip,f)
        if crop=='elbow':c=rig.pose.bones['Forearm.R'].head;size=.52;wh=(600,520)
        elif crop=='inside':c=rig.pose.bones['Forearm.R'].head;size=.34;wh=(540,540)
        elif crop=='hands':c=rig.pose.bones['Hand.R'].tail;size=.34;wh=(600,480)
        else:c=(0,-.12,.98);size=2.23;wh=(620,800)
        fn=out/f'{clip}{f}_{crop}_{a}.png'
        shoot(sc,fn,camera(sc,c,a,el,size,*wh),action=clip)
        print('BR_VIEW',fn.name)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    plan=[('Bend',f,'elbow',-95,12) for f in [0,30,60]]+[('Bend',60,'inside',-32,15),
      ('Watch',44,'full',-30,10),('Turn',36,'hands',-70,14),('Watch',80,'hands',-152,30),('Watch',80,'full',34,10)]
    for name in args[2:]:review(Path(args[0])/name,Path(args[1])/name,plan)
