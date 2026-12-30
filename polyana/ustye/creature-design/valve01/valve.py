"""Five short slits in the existing M6-2-B funnel. Local Blender pose test."""
import sys,math,time,json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'spitter02'))
import field
import model,light,finish,check,bpy
from shape import X,Y,Z,TIP,tube,Part,bones,hide,uv
from motion import curve,window
from math import sin,cos,pi
field.weathered=True
N=85
M=N//5
CUT=80
S=.333+(TIP-.333)*(CUT-19)/69
P,Q,T=tube(S)
BASE=1+CUT*N
OFFSET=13
TOOTH=.013
def section(i,t,x,op,inside=False):
    a0=2*pi*(OFFSET+i*M+M/2)/N
    a=a0+x*pi/5*(1-(.035+.226*op)*(t**1.65))
    e=X*cos(a)+Q*sin(a)
    h=hide(S,a)
    r0=float(np.dot((h-P),e))
    blend=t*t*(3-2*t)
    point=1-x*x
    v=op
    closed=.025+.006*point
    spread=.173+.037*point+.007*cos(i*3+.4)
    reach=(.158+.047*point+.006*cos(i*4.4))*(1.-.105*v)
    z=t*reach
    r=r0*(1-blend)+blend*(closed+v*(spread-closed))+.020*sin(t*pi)
    r+=.005*sin(2.5*x+.23*i)*sin(pi*t)
    if inside:
        wall=(1-t)*.097+t*.020
        r-=wall
        r+=.003*cos(x*8.6+.12*i)*sin(t*pi)
    return P+T*z+e*r
def valve(op):
    body=field.body(N,69)
    part=Part('Body')
    part.v=list(body.v[:BASE+N])
    part.w=body.w[:BASE+N]
    part.hues=body.hues[:BASE+N]
    part.f=body.f[:N*(CUT+1)]
    part.uvs=body.uvs[:N*(3+CUT*4)]
    w={'Valve':1.}
    inner=[]
    for i in range(5):
        for j in range(M):
            inner.append(part.point(section(i,0,2*j/M-1,op,True),w,.45))
    # Continue the inner wall back to the bottom of the throat.
    prev=inner
    for frac,z,r in [(.29,-.026,.061),(.61,-.051,.042),(.89,-.072,.020)]:
        row=[]
        for j in range(N):
            a=2*pi*(j+OFFSET)/N
            row.append(part.point(P+T*z+(X*cos(a)+Q*sin(a))*r,w,.4))
        part.bridge(prev,row,'throat',.74 if prev is inner else last,.74+.24*frac)
        last=.74+.24*frac
        prev=row
    pole=part.point(P-T*.079,w,.1)
    part.end(row,pole,'throat',last,.998)
    for i in range(5):
        # Five shells with a common rear ring. Separate lips only past the cut.
        outer=[BASE+(OFFSET+i*M+j)%N for j in range(M+1)]
        inward=[inner[(i*M+j)%N] for j in range(M+1)]
        v0=.35+(S-.333)/(TIP-.333)*.634
        for num in range(1,13):
            t=num/12.
            out=[];ins=[]
            for j in range(M+1):
                x=j*2/M-1
                po=section(i,t,x,op)
                pi0=section(i,t,x,op,True)
                out.append(part.point(po,w,1.))
                ins.append(part.point(pi0,w,1.))
            for j in range(M):
                u0=((OFFSET+i*M+j)%N)/N;u1=u0+1/N
                v1=v0+(.984-v0)*(num-1)/12
                v2=v0+(.984-v0)*num/12
                part.face((outer[j],outer[j+1],out[j+1],out[j]),'body',[(u0,v1),(u1,v1),(u1,v2),(u0,v2)])
                v1=.74-.46*(num-1)/12
                v2=.74-.46*num/12
                part.face((inward[j],inward[j+1],ins[j+1],ins[j]),'throat',[(u0,v1),(u1,v1),(u1,v2),(u0,v2)],True)
            if num==12:
                rootpair=(outer,inward)
            else:
                for k,rev in ((0,False),(-1,True)):
                    u=t*.72
                    part.face((outer[k],out[k],ins[k],inward[k]),'throat',[(u-.06,.16),(u,.16),(u,.49),(u-.06,.49)],rev)
            outer=out;inward=ins
        # A rounded, thicker lip returns to the burgundy inner face.
        prev=outer;rim=[outer]
        for v in (.23,.59,.84,1.):
            ring=[]
            for j in range(M+1):
                p=part.v[outer[j]];q=part.v[inward[j]]
                r=p*(1-v)+v*q+T*(sin(v*pi)*.008*sin(j*pi/M)**.33)
                if v==1:ring.append(inward[j])
                else:ring.append(part.point(r,w))
            part.bridge(prev,ring,'throat',0. if prev is outer else prev_v,.28*v,circular=False)
            prev=ring;prev_v=.28*v;rim.append(ring)
        for k,rev in ((0,False),(-1,True)):
            ids=[rootpair[0][k]]+[row[k] for row in rim]+[rootpair[1][k]]
            tex=[(.66,.16)]+[(.72,.16+.33*x) for x in (0.,.23,.59,.84,1.)]+[(.66,.49)]
            center=part.point(np.mean([part.v[j]for j in ids],axis=0),w)
            for idx,a in enumerate(ids):
                b=(idx+1)%len(ids)
                part.face([a,ids[b],center],'throat',[tex[idx],tex[b],(.69,.33)],rev)
    return part.arrays()
def teeth(op):
    ob=Part('Teeth')
    w={'Valve':1.}
    for lobe in range(5):
        for side in (-1,1):
            for i in range(6):
                t=.175+.112*i
                x=.38*side+.028*sin(3*lobe+i*.42)
                def pt(y,z):return section(lobe,y,z,op,True)
                center=pt(t,x)
                tx=pt(t,x+.003)-pt(t,x-.003);tx/=np.linalg.norm(tx)
                ty=pt(t+.003,x)-pt(t-.003,x);ty/=np.linalg.norm(ty)
                normal=np.cross(tx,ty);normal/=np.linalg.norm(normal)
                h=TOOTH*(.87+.34*sin(i*.7))*(1.-.39*(i/5)**3)
                end=center-normal*h-ty*.0034
                vertices=[];middle=[]
                for j in range(5):
                    a=j*2*pi/5
                    o=pt(t+.041*sin(a),x+.083*cos(a))
                    a0=o+.0038*normal
                    vertices.append(ob.point(a0,w))
                    middle.append(ob.point((o-center)*.59+.47*(center+.0038*normal)+.53*end,w))
                tip=ob.point(end,w)
                cap=ob.point(center+.006*normal,w)
                ob.bridge(vertices,middle,'tooth',.01,.60,True)
                ob.end(middle,tip,'tooth',.60,.99,True)
                ob.end(vertices,cap,'tooth',.01,.001)
    return ob.arrays()
def anatomy(path,draft=False,lite=True):
    data=field.old.load_data(path)
    body=valve(0)
    comb=teeth(0)
    for ob,make in [(body,valve),(comb,teeth)]:
        ob.shapes={'Petals':make(1).v}
    parts=[body,comb]
    for side in (-1,1):parts.extend([field.old.hood(side,32),field.old.pocket(side,data)])
    return parts
def openness(name,f):
    if name.startswith('Spit'):
        return curve(f,[(0,.045),(17,.014),(32,.16),(65,.85),(79,1.),(88,1.),(97,.615),(105,.56),(116,.35),(142,.065),(165,.12),(216,.045)])
    if name in ('Idle','Watch'):
        return .045+(.108 if name=='Watch' else .067)*sin(2*pi*f/model.LENGTHS[name])**2
    if name=='Cancel':return .045+.73*window(f,12,69,75,142)
    if name=='Flinch':return .045+.20*window(f,0,7,9,38)
    return curve(f,[(0,.045),(21,.42),(71,.028),(145,.011)])
# Shared pose control. Drivers stay inside the .blend and export to glTF weights.
def install():
    model.anatomy=anatomy
    legacy=model.attach
    prior_pose=model.pose
    prior_set=model.set_pose
    def apply(rig,part,material=None):
        keys=part.shapes
        custom='Petals' in keys
        if custom:part.shapes={}
        ob=legacy(rig,part,material)
        part.shapes=keys
        if custom:
            ctrl=rig.pose.bones['Valve']
            ctrl['Petals']=.045
            ctrl.id_properties_ui('Petals').update(min=0.,max=1.,default=.045)
            ob.shape_key_add(name='Basis')
            sk=ob.shape_key_add(name='Petals',from_mix=False)
            sk.data.foreach_set('co',keys['Petals'].astype('f').ravel())
            d=sk.driver_add('value').driver;d.type='AVERAGE'
            v=d.variables.new();v.type='SINGLE_PROP'
            v.targets[0].id=rig
            v.targets[0].data_path='pose.bones["Valve"]["Petals"]'
        return ob
    def pose(name,f):return dict(prior_pose(name,f),petals=openness(name,f))
    def put(rig,p,frame=None):
        b=rig.pose.bones['Valve']
        b['Petals']=p['petals']
        if frame is not None:b.keyframe_insert(data_path='["Petals"]',frame=frame,group='Valve')
        prior_set(rig,p,frame)
    model.pose=pose;model.set_pose=put;model.attach=apply
def mount(w):
    install()
    s,r,parts,o=model.assemble(w,False,True)
    maps=w.parent/'Spitter02/Reef03'
    mat=finish.standard(maps)
    finish.paint_obs(o,mat)
    finish.occlusion(o,parts,maps)
    shade=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image.name=='M6_Hide')
    mat.node_tree.nodes.active=shade
    return s,r,parts,o
def test(w,folder):
    s,r,parts,o=mount(w)
    folder.mkdir(exist_ok=False)
    light.lighting(s,550,12)
    for f in (0,59,80,103):
        model.set_pose(r,model.pose('Spit',f));bpy.context.view_layer.update()
        light.aim(s,27,15,1.22,(0.,-.43,1.19))
        light.render(s,folder/('f%d.png'%f))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    test(Path(args[0]),Path(args[0])/args[1])
