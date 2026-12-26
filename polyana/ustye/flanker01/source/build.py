"""Build the derived model with the M2-1 export functions, keeping source files untouched."""
import sys,json,time,math,struct,hashlib
from pathlib import Path
import bpy
from mathutils import Vector
start=time.perf_counter()
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
work=Path(bpy.data.filepath).parent.parent
sys.path[:0]=[str(Path(__file__).parent),str(work/'motion')]
import form
import donor_export as base
import clips
from anatomy import R,LEGS,Z,v,gd,ball,Frame,Goal
from math import degrees,radians,sin,cos,pi
def phase(msg):
    print("STAGE",msg,round(time.perf_counter()-start,3),flush=True)

old={k:p.copy() for k,p in R.items()}
for name,q in old.items():
    part='Body'
    if name in ('head','nose','chin','jaw','fang','ear'):part='Head'
    if name in ('shoulder','elbow','wrist','fball','ftoe'):part='Fore'
    if name in ('hip','knee','hock','hball','htoe'):part='Hind'
    R[name]=form.morph(part,q)
for i,(y,z) in enumerate([(-.672,.812),(-.794,.836),(-.941,.87),(-1.217,.907),(-1.53,1.008)]):
    R['tail'+str(i)]=v(0,y,z)
base.B=base.layout()
(out/'rest.json').write_text(json.dumps({k:list(p) for k,p in R.items()},indent=2))
original_skin=base.skin
source_objects=[ob for ob in bpy.context.scene.objects if ob.type=='MESH']
source_count=sum(len(o.data.vertices) for o in source_objects)
uv=source_objects[0].data.uv_layers.active.name
counts={}
def adapted_skin(rig):
    for ob in source_objects:
        if ob.name.startswith("Paw"):form.four_toes(ob)
    # Calculate weights on the donor cage before changing its proportions.
    original_skin(rig)
    soles={}
    for o in source_objects:
        for vert in o.data.vertices:
            vert.co=form.morph(o.name,vert.co)
        o.data.update()
        if o.name.startswith("Paw"):
            leg=o.name[3]+o.name[-1]
            lower=[vert.co.copy() for vert in o.data.vertices if abs(vert.co.z)<.00008]
            soles[leg]=gd(min(lower,key=lambda p:(p-ball(leg)).length))
    # Keep tail-body skinning on the new base section, clear far-end bone influence.
    trunk=bpy.data.objects['Body']
    for vertex in trunk.data.vertices:
        x,y,z=vertex.co
        if y>=-.69:continue
        for g in list(vertex.groups):
            trunk.vertex_groups[g.group].remove([vertex.index])
        values=base.mix(y,[(-1.10,'Tail2'),(-.991,'Tail2'),(-.79,'Tail1'),(-.71,'Tail0'),(-.65,'Pelvis')])
        for name,value in values.items():
            if value>1e-6:trunk.vertex_groups[name].add([vertex.index],value,'REPLACE')
    form.shade(work/'donor/2k')
    fin=form.fins(rig,form.leaf_paint(out/'Tail.png'),uv)
    counts['new_fin_vertices']=len(fin.data.vertices)
    base.active(trunk)
    for o in [*source_objects,fin]:o.select_set(True)
    bpy.ops.object.join()
    trunk.name='Flanker'
    trunk.data.name='Flanker'
    verts=[p.co for p in trunk.data.vertices]
    length=max(p.y for p in verts)-min(p.y for p in verts)
    assert abs(length-2.62)<.00025,(length,'length')
    counts.update(source=source_count,vertices=len(verts),triangles=sum(len(f.vertices)-2 for f in trunk.data.polygons),
                  length_m=length,materials=len(trunk.data.materials))
    (out/'shape.json').write_text(json.dumps(counts,indent=2))
    print("SHAPE",counts,flush=True)
    phase("mesh+skin")
    return soles

# A ninety-degree bend starts and ends on the phase of the existing run.
# Map each original contact to a fixed point on the curved strip of ground.
from functools import lru_cache
STRIDE=clips.STRIDE
SPAN=3*STRIDE
STRAIGHT=1.41
STEPS=clips.N*3
def angle(s):
    k=form.sat((s-STRAIGHT)/(SPAN-2*STRAIGHT))
    return (k-.5*sin(2*pi*k)/pi)*90

@lru_cache(maxsize=1800)
def path(s,side):
    if s<=STRAIGHT:return v(0,s,0)
    if s>=SPAN-STRAIGHT:
        d=SPAN-STRAIGHT-s
        if d<-.0000001:return path(SPAN-STRAIGHT,side)+v(d*side,0,0)
    dx=dy=0.
    h=(s-STRAIGHT)/120.
    for j in range(120):
        yaw=radians(side*angle(STRAIGHT+h*(j+.5)))
        dx-=sin(yaw)*h;dy+=cos(yaw)*h
    return v(dx,STRAIGHT+dy,0)
def flank(i,side):
    frame=clips.run(i%clips.N)
    s=i*SPAN/STEPS
    yaw=side*angle(s)
    frame.root=path(s,side).copy()
    frame.yaw=yaw
    for leg,g in frame.goals.items():
        along=s+g.p.y
        q=Z(side*angle(along))
        pin=path(along,side)+q@v(g.p.x,0,g.p.z)
        g.p=frame.local(pin)
        g.q=Z(-yaw)@q@g.q
    u=form.sat((s-STRAIGHT)/(SPAN-2*STRAIGHT))
    lift=form.ease(i/34)*form.ease((STEPS-i)/34)
    k=side*lift
    frame.arc=k
    # Carry the outside thigh away from the torso during flight only.
    for leg,g in frame.goals.items():
        if leg[0]!='H' or g.g:continue
        release=form.curve(g.p.z,.083,.242)
        if (leg[-1]=='R')==(side>0):
            g.p.x+=k*release*.172
            g.p.y-=lift*release*.088
        else:
            g.p.x-=k*release*.046
    frame.front.x-=.076*k
    frame.hip.x-=.081*k
    frame.front.z-=.044*lift
    frame.bank-=13*k
    frame.tilt-=6*k
    frame.twist+=18*k
    frame.hip_turn-=11*k
    frame.look+=24*k
    frame.aim+=27*k
    frame.roll-=9*k
    frame.open+=17*lift
    frame.wag+=53*k
    frame.delay+=12*k
    frame.tail-=14*lift
    frame.bend+=.012*lift
    return frame

def inherited(full,controls):
    existing=clips.library(full,controls)
    for suffix,side in [('Left',1),('Right',-1)]:
        existing['flank'+suffix]=(STEPS,lambda i,sgn=side:flank(i,sgn),False,[(STEPS//2,'apex')])
    return existing

base.skin=adapted_skin
base.library=inherited
phase('begin')
base.make()
phase("export")
info=json.loads((out/'motion.json').read_text())
for name in ['flankLeft','flankRight']:
    info['clips'][name]['states']=['run','run']
(out/'motion.json').write_text(json.dumps(info,ensure_ascii=False,separators=(',',':')))
# Blender emits the green and blue ORM channels. The same source has AO in red.
b=(out/'Hound.glb').read_bytes()
length=struct.unpack_from('<I',b,12)[0]
model=json.loads(b[20:20+length])
pbr=next(m for m in model['materials'] if m.get('name')=='Flanker')
pbr['occlusionTexture']={**pbr['pbrMetallicRoughness']['metallicRoughnessTexture'],'strength':.65}
raw=json.dumps(model,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
raw+=b' '*(-len(raw)%4)
data=struct.pack('<4sIII4s',b'glTF',2,20+len(raw)+len(b[20+length:]),len(raw),b'JSON')+raw+b[20+length:]
(out/'Flanker.glb').write_bytes(data)
print('COMPLETE',len(model['skins'][0]['joints']),len(model['animations']),len(model['materials']),len(model['images']))
phase('packed')
