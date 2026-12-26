"""Generate a playable M2-3 from an unmodified Hound mesh and retimed clips."""
import sys,json,time,math,struct
from pathlib import Path
import bpy
from mathutils import Vector
start=time.perf_counter()
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
work=Path(bpy.data.filepath).parent.parent
sys.path[:0]=[str(Path(__file__).parent),str(work/'motion')]
import form,surface
from form import CFG,SIZE
sys.argv.extend(['--scale',str(SIZE)])
import export_scaled as base
import movement
from anatomy import R,LEGS,Z,v,gd,ball,Frame,Goal

def stage(msg):print("STAGE",msg,round(time.perf_counter()-start,3),flush=True)

form.adapt_rest(R)
base.B=base.layout()
(out/'rest.json').write_text(json.dumps({k:list(p*SIZE) for k,p in R.items()},indent=2))
original_skin=base.skin
source_objects=[ob for ob in bpy.context.scene.objects if ob.type=='MESH']
source_count=sum(len(o.data.vertices) for o in source_objects)
uv=source_objects[0].data.uv_layers.active.name

def adapted_skin(rig):
    for ob in source_objects:
        if ob.name.startswith("Paw"):surface.four_toes(ob)
    original_skin(rig)
    soles={}
    for o in source_objects:
        form.morph(o,SIZE)
        if o.name.startswith("Paw"):
            leg=o.name[3]+o.name[-1]
            lower=[vert.co.copy() for vert in o.data.vertices if abs(vert.co.z)<.00008]
            soles[leg]=gd(min(lower,key=lambda p:(p-ball(leg)*SIZE).length))
    trunk=bpy.data.objects['Body']
    withers=max(q.co.z for q in trunk.data.vertices if .2<q.co.y/SIZE<.46)
    skin=surface.shade(work/'donor/2k')
    skin.name='Matron'
    chip=surface.material("Fractured horn")
    shader=chip.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(.51,.324,.200,1)
    shader.inputs['Roughness'].default_value=.71
    new=form.Features()
    new.crest();new.scar(trunk)
    details=new.create(rig,chip,uv)
    base.active(trunk)
    for o in [*source_objects,details]:o.select_set(True)
    bpy.ops.object.join()
    trunk.name='Matron'
    trunk.data.name='Matron'
    verts=[p.co for p in trunk.data.vertices]
    length=max(p.y for p in verts)-min(p.y for p in verts)
    assert abs(length-CFG['length'])<.0004,(length,'length')
    assert abs(withers-CFG['withers'])<.005,withers
    counts=dict(source=source_count,vertices=len(verts),triangles=sum(len(f.vertices)-2 for f in trunk.data.polygons),
                length_m=length,withers=withers,width=2*max(p.x for p in verts),materials=len(trunk.data.materials))
    (out/'shape.json').write_text(json.dumps(counts,indent=2))
    print("SHAPE",counts,flush=True)
    stage("mesh+skin")
    return soles

base.skin=adapted_skin
base.library=movement.all_clips
stage("begin")
base.make()
stage("export")
info=json.loads((out/'motion.json').read_text())
for side in ('Left','Right'):
    state='broadside'+side
    info['clips']['block'+side]['states']=['stand',state]
    info['clips']['release'+side]['states']=[state,'stand']
    for stem in ('watch','pin'):info['clips'][stem+side]['states']=[state,state]
info['nose_rest']=gd(R['nose']*SIZE)
info['roll_z_units']='normalised_xyz_before_uniform_scale'
(out/'motion.json').write_text(json.dumps(info,ensure_ascii=False,separators=(',',':')))
b=(out/'Matron.glb').read_bytes()
length=struct.unpack_from('<I',b,12)[0]
model=json.loads(b[20:20+length])
pbr=next(m for m in model['materials'] if m.get('name')=='Matron')
pbr['occlusionTexture']={**pbr['pbrMetallicRoughness']['metallicRoughnessTexture'],'strength':.65}
raw=json.dumps(model,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
raw+=b' '*(-len(raw)%4)
data=struct.pack('<4sIII4s',b'glTF',2,20+len(raw)+len(b[20+length:]),len(raw),b'JSON')+raw+b[20+length:]
(out/'Matron.glb').write_bytes(data)
print('COMPLETE',len(model['skins'][0]['joints']),len(model['animations']),len(model['materials']),len(model['images']))
stage('packed')
