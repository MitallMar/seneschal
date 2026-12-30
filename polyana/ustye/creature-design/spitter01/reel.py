"""Blender studio. Keep poses, camera and the actual deformed surface together."""
import sys,json,time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parents[2]/'tools'/'capture01'))
from light import *
import frame,blender_capture
from bpy_extras.object_utils import world_to_camera_view

def shoot(dest):
    dest.mkdir(exist_ok=False)
    s=bpy.context.scene
    rig=bpy.data.objects['Spitter']
    device(s)
    s.render.resolution_x=s.render.resolution_y=820
    s.render.use_compositing=False
    s.render.film_transparent=True
    s.cycles.samples=20
    s.render.resolution_percentage=100
    def point(v):
        q=world_to_camera_view(s,s.camera,rig.matrix_world@Vector(v))
        return [float(q.x)*820,(1.-float(q.y))*820]
    records=[]
    for f in range(378):
        name='Idle' if f<270 else 'Spit'
        if f==0 or f==270:activate(rig,name)
        tick=2*(f%135) if name=='Idle' else 2*(f-270)
        s.frame_set(tick+1)
        az=48.+360.*f/270 if f<270 else 48.
        aim(s,az,19.,1.98,(0.,0.,.726))
        bpy.context.view_layer.update()
        g=bpy.context.evaluated_depsgraph_get()
        bones={b.name:[point(b.head),point(b.tail)]for b in rig.pose.bones}
        sacs={}
        for side in ('L','R'):
            obj=bpy.data.objects['Bellows.'+side]
            x=evaluated(obj,g)
            sk=obj.data.shape_keys
            p,d,u,v=sac_frame(1 if side=='L' else -1)
            basis=rig.pose.bones['Socket.'+side]
            vec=Vector(basis.tail-basis.head).normalized()
            local=(x-np.array(basis.head))@np.array(vec)
            end=x[np.argmax(local)]
            sacs[side]=dict(weights=[sk.key_blocks[k].value for k in MORPHS],edge=point(end),extent=float(local.max()))
        records.append(dict(name=name,tick=tick,az=round(az%360,4),bones=bones,sacs=sacs))
        png=dest/('%04d.png'%f)
        render(s,png)
        if f in (0,67,135,202,270,314,315,317,320,323,324,330,346,377):
            meta=blender_capture.snapshot(s,scene_id='Spitter01',take='Review',seconds=tick/60,
                 conditions=dict(light='studio',exposure=0,post='AgX',warmup=0,lod=0,clip=name),objects=['Spitter'])
            frame.save(png,meta)
        if f%45==0:print(f,flush=True)
    (dest/'projection.json').write_text(json.dumps(records))
if __name__=='__main__':shoot(Path(sys.argv[-2])/sys.argv[-1])
