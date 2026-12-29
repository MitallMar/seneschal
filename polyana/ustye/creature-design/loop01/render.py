"""Create a separate local stand, then capture stills or an unretimed action."""
from pathlib import Path
import sys,json,time
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import bpy
import stage

def setup(scene,samples,width,height):
    pr=bpy.context.preferences.addons['cycles'].preferences
    try:
        pr.compute_device_type='OPTIX';pr.refresh_devices()
        if any(d.type=='OPTIX' for d in pr.devices):
            for d in pr.devices:d.use=(d.type=='OPTIX')
            scene.cycles.device='GPU'
    except Exception as e: print('CPU fallback',e)
    scene.cycles.samples=samples
    scene.render.resolution_x=width;scene.render.resolution_y=height
    scene.cycles.use_denoising=True

def capture(scene,out,name,frame_no,cam,show,take):
    import blender_capture,frame
    scene.frame_set(frame_no)
    scene.camera=bpy.data.objects[cam]
    legs=bpy.data.collections['Gauge | two shins']
    legs.hide_render=not show
    bpy.context.view_layer.update()
    f=out/(name+'.png')
    scene.render.filepath=str(f)
    meta=blender_capture.snapshot(scene,scene_id='Loop01:'+out.parent.name,
         take=take, seconds=(frame_no-1)/scene.render.fps,
         conditions={'light':'Oculus, Cool rim, Bounce','exposure':scene.view_settings.exposure,
            'post':scene.view_settings.look,'warmup':0,'lod':0,'samples':scene.cycles.samples,
            'gauge':show,'actor':'Petlya','clip':'M5_Cinch'},
         objects=['Petlya','Grip ledge']+(['calf gauges'] if show else []))
    bpy.ops.render.render(write_still=True)
    frame.save(f,meta)
    print('FRAME',f.name,frame_no,show,flush=True)

def main():
    cap,dest,task=sys.argv[sys.argv.index('--')+1:][:3]
    sys.path.insert(0,cap)
    out=Path(dest);out.mkdir(exist_ok=True,parents=True)
    scene=bpy.context.scene
    scene.render.use_compositing=False;scene.render.use_border=False;scene.render.use_multiview=False
    bpy.context.preferences.filepaths.save_version=0
    if 'Gauge | two shins' not in bpy.data.collections:
        stage.stage(scene)
        scene.frame_set(158)
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
                area.spaces.active.shading.color_type='MATERIAL'
        bpy.ops.wm.save_as_mainfile(filepath=str(out.parent/'Stand.blend'),compress=True)
    if task=='stage':return
    if task=='preview':
        setup(scene,5,928,696)
        for n,i,c,v in [('stand',1,'Noose',False),('hold',157,'Catch',True),('front',154,'Front',True),
                       ('anchor',1,'Palm',False),('start',1,'Catch',True),('reach',109,'Catch',True)]:
            capture(scene,out,n,i,c,v,task)
    elif task=='stills':
        setup(scene,28,1920,1440)
        for n,i,c,v in [('Petlya',1,'Noose',False),('contact',158,'Catch',True),
            ('open',1,'Catch',True),('release',229,'Catch',True),('sweep',112,'Catch',True),
            ('anchor',158,'Palm',False),('face',159,'Front',True),('overhead',158,'Top',True)]:
            capture(scene,out,n,i,c,v,task)
    elif task=='movie':
        setup(scene,7,1280,900)
        scene.camera=bpy.data.objects['Catch']
        scene.render.filepath=str(out/'cinch-')
        scene.frame_start=1; scene.frame_end=299;scene.frame_step=2
        bpy.ops.render.render(animation=True)
    else: raise ValueError(task)
if __name__=='__main__':main()
