"""Render the saved model, including shape key studies. No changes written to the source file."""
import bpy,sys,math,argparse
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
import build

scene=bpy.context.scene
parser=argparse.ArgumentParser()
parser.add_argument('out',type=Path)
parser.add_argument('--size',type=int,default=2000)
parser.add_argument('--samples',type=int,default=32)
parser.add_argument('--angles',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.out.mkdir(parents=True,exist_ok=True)
build.gpu()
cam=scene.camera
hero=bpy.data.objects['T8 | Тягун']
def snap(name):
    scene.render.filepath=str(args.out/(name+'.png'))
    scene.cycles.samples=args.samples
    bpy.ops.render.render(write_still=True)

if args.angles:
    for deg in range(0,360,45):
        build.frame('Portrait',args.size)
        scene.render.resolution_y=round(.69*args.size)
        a=math.radians(deg)
        target=Vector((-.145,0,.62))
        cam.location=target+Vector((-8*math.cos(a),8*math.sin(a),2.45))
        build.point(cam,target)
        snap('turn-%03d'%deg)
else:
    build.frame('Portrait',args.size)
    target=Vector((-.13,0,.615))
    cam.location=target+Vector((-3.9,-7.4,1.93))
    build.point(cam,target)
    axis=cam.rotation_euler.to_quaternion() @ Vector((1,0,0))
    for index,sign in ((1,-1),(2,1)):
        clone=hero.copy()
        clone.data=hero.data.copy()
        hero.users_collection[0].objects.link(clone)
        clone.location+=axis*sign*3.59
        clone.data.shape_keys.key_blocks[index].value=1.
        assert hero.data.shape_keys.key_blocks[index].value==0.
    # Uniformly illuminate all three studies.
    for light in list(bpy.data.lights):
        obj=next(o for o in bpy.data.objects if o.type=='LIGHT' and o.data==light)
        obj.location*=3.7
        build.point(obj,(0,0,.45))
        light.size*=3.7
        light.energy*=3.7**2
    cam.data.ortho_scale=11.11
    scene.render.resolution_y=round(args.size*.218)
    snap('Morph')
