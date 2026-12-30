"""Non-destructive Spitter comparison using the existing rig and verified bag sample."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import field
import model,light,finish,check
import bpy
import numpy as np

def load(base,low=True,style='new',maps=None):
    if style!='old':
        model.anatomy=field.anatomy
    s,r,parts,o=model.assemble(base,False,low)
    if maps is not None:
        mat=finish.standard(maps)
        finish.paint_obs(o,mat)
        finish.occlusion(o,parts,maps)
    return s,r,parts,o
def shot(base,dst,low,style,maps):
    s,r,parts,o=load(base,low,style,maps)
    light.lighting(s,762,16)
    dst.mkdir(exist_ok=False)
    for desc,name,f,az,el in [('rest','Idle',0,40,17),('top','Idle',0,0,89.9),('aim','Spit',86,35,18),
                ('empty','Spit',111,35,18),('high','Idle',0,34,49),('side','SpitLeft',93,90,17),
                ('back','Idle',8,165,22)]:
        light.aim(s,az,el,1.95 if desc!='top' else 1.63,(0,-.045,.72))
        model.set_pose(r,model.pose(name,f));bpy.context.view_layer.update()
        png=dst/(desc+'.png')
        light.render(s,png)
        sys.path.insert(0,str(HERE.parents[2]/'tools/capture01'))
        import frame,blender_capture
        meta=blender_capture.snapshot(s,scene_id='M6-2',take=desc,seconds=f/60,
            conditions=dict(light='studio',exposure=0,post='AgX',warmup=0,lod=1 if low else 0,clip=name),objects=['Spitter'])
        meta['frame']=f
        frame.save(png,meta)
def test(base,dst,low):
    s,r,parts,o=load(base,low)
    dst.mkdir(exist_ok=False)
    check.check_scene(s,r,parts,o,dst)
def main():
    args=sys.argv[sys.argv.index('--')+1:]
    field.weathered='weathered' in args
    base=Path(args[0]);dst=base/args[1]
    if 'master' in args:
        model.anatomy=field.anatomy
        finish.master(base,dst,base/args[2],True)
    elif 'verify' in args:
        out=dst/'verify';out.mkdir(exist_ok=False)
        parts=field.anatomy(base.parent/'Bellows01'/'P17'/'solution.npz',lite=True)
        check.check_scene(bpy.context.scene,bpy.data.objects['Spitter'],parts,
            {p.name:bpy.data.objects[p.name] for p in parts},out,True)
    elif 'check' in args:test(base,dst,'high' not in args)
    else:
        style='old' if 'old' in args else 'new'
        folder=base/args[2] if args[2]!='clay' else None
        shot(base,dst,'high' not in args,style,folder)
if __name__=='__main__':main()
