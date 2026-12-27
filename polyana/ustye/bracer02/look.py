"""Orthographic inspection of the Sculta blockout and finished GLBs."""
import bpy,numpy as np,math,sys,json
from mathutils import Vector as V,Matrix as M
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from arm import save,read
pal={'Hide':'975729','Wrap':'44221b','Iron':'3e3933','Edge':'c6965d','Thread':'e9c598','Bronze':'c68d41','Horn0':'c0874e','Horn1':'bc9464','Horn2':'936042'}
def color(s):return [pow(int(s[i:i+2],16)/255,2.2) for i in [0,2,4]]+[1.]
def studio(mode,base,detail=8):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.world=bpy.data.worlds.new('Studio');s.world.color=(.082,.106,.114)
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.render.film_transparent=False
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.render.resolution_percentage=100
    c=bpy.data.cameras.new('Studio');cam=bpy.data.objects.new('Studio',c)
    s.collection.objects.link(cam);s.camera=cam;c.type='ORTHO'
    if mode.startswith('clay') or mode=='parts':
        s.render.engine='BLENDER_WORKBENCH'
        sh=s.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl'
        sh.color_type='OBJECT' if mode=='parts' else 'SINGLE';sh.single_color=(.63,.61,.55)
        sh.show_specular_highlight=True;sh.show_cavity=True;sh.cavity_type='BOTH'
        sh.show_shadows=False;sh.show_object_outline=False;sh.background_type='WORLD'
        s.display.render_aa='16'
    else:
        s.render.engine='CYCLES';s.cycles.samples=detail;s.cycles.max_bounces=4
        s.cycles.use_denoising=True
        s.world.color=(.30,.365,.41)
        s.render.film_transparent=True
        for i,(p,e,size,aspect,col) in enumerate([
                 ((-1.6,-1.7,2.5),122,1.35,1.,(1.,.876,.69)),((1.28,-1.35,.42),48,1.15,.42,(.66,.83,1.)),
                 ((.85,.94,1.26),114,.94,.33,(1.,.79,.6)),((-.55,.92,-.65),48,.84,.42,(.83,.90,1.)),
                 ((-.48,-.5,-1.8),25,1.35,.35,(1.,.78,.55))]):
            l=bpy.data.lights.new('Softbox','AREA');l.energy=e;l.size=size;l.shape='RECTANGLE';l.size_y=size*aspect;l.color=col
            o=bpy.data.objects.new('Light'+str(i),l);s.collection.objects.link(o)
            o.location=V(p)+V((0,0,.142));o.rotation_euler=(-V(p)).to_track_quat('-Z','Y').to_euler()
    return s
def view(s,out,a,el,scale,w,h,roll=0,center=(0,0,.142)):
    x,y=map(math.radians,[a,el])
    d=V((math.sin(x)*math.cos(y),-math.cos(x)*math.cos(y),math.sin(y)))
    c=s.camera
    c.matrix_world=M.Translation(V(center)+d*4)@(-d).to_track_quat('-Z','Y').to_matrix().to_4x4()@M.Rotation(math.radians(roll),4,'Z')
    c.data.ortho_scale=scale;s.render.resolution_x=w;s.render.resolution_y=h
    bpy.context.view_layer.update()
    s.render.filepath=str(out)
    bpy.ops.render.render(write_still=True)
    save(out.with_suffix('.json'),dict(camera=np.array(c.matrix_world).tolist(),projection=np.array(c.calc_matrix_camera(
       bpy.context.evaluated_depsgraph_get(),x=w,y=h)).tolist(),size=[w,h],scale=scale,angle=a,pitch=el,roll=roll,target=list(center)))
def run(src,d,mode,angles,lod=False):
    d.mkdir(exist_ok=True,parents=True)
    s=studio(mode,src)
    path=src/('raw' if mode in ('parts','clay') else 'coat/steel')
    bpy.ops.import_scene.gltf(filepath=str(path)+('_lod' if lod else '')+'.glb')
    for o in s.objects:
        if o.type=='MESH':o.color=color(pal.get(o.name.split('_')[0],'888888'))
    for code in angles:
        v=code.split('_');az=int(v[0]);el=int(v[1]) if len(v)>1 else 12
        view(s,d/(code+'.png'),az,el,.309,680,704)
    print("BR_VIEWS",src.name,len(angles))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    run(*map(Path,args[:2]),args[2],args[3:])
