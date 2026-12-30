"""Blender 5.2.1 / centimetres on paper, metres in the file. Two held poses."""
import bpy, sys, json, math
from math import cos, sin, sqrt, pi, radians
from mathutils import Vector as V
from pathlib import Path
out=Path(sys.argv[-1])
profile=[(8.5,-8.8),(9.5,-4),(11.3,1.8),(15,4),(18.7,2.6),(20.2,-1),(21.2,-3.5),(23.9,-2.1),(25.7,-.15)]
width=[0,0,6.1,8.6,8.35,6.9,5.4,4.0,0]
floor=[(0,-12.5),(8.5,-12.5),(12,-9),(16,-6.5),(19,-6),(21.5,-5.45),(24,-3.65),(26,-1.45),(27.5,0),(31,0),(34,0)]
def depth(r,a):
    # Five channels cut into a continuous stone bed, no horizontal plane inside.
    q=0.5-0.5*cos(5*(a-pi/5))
    r*=1+.255*q**2*min(1,max(0,(r-8)/8))
    for (x,z),(b,h) in zip(floor,floor[1:]):
        if r<=b:return z+(h-z)*(r-x)/(b-x)
    return 0.
def path(j,cast):
    ang=(1+2*j)*pi/5
    R=V((cos(ang),sin(ang),0)); T=V((-sin(ang),cos(ang),0)); Z=V((0,0,1))
    p=[R*r+Z*z for r,z in profile]
    L=[(y-x).length for x,y in zip(p,p[1:])]
    s=1 if j==0 else -1
    if cast:
        ys=[abs(p[0].y),6.5,8.1,9.1,9.4,8.7,7.7,5.8,4.7]
        zs=[p[0].z,-4.4,.5,2.7,3.5,3,2.2,1.3,1.25]
        for i,l in enumerate(L,1):
            dy=ys[i]-ys[i-1]; dz=zs[i]-zs[i-1]
            p[i]=V((p[i-1].x+sqrt(l*l-dy*dy-dz*dz),ys[i]*s,zs[i]))
    return R,T,Z,p,s
def blueprint(throw=False,closed=False):
    bones={}; wires=[]
    def add(name,a,b,parent,kind):
        bones[name]=(V(a),V(b),parent,kind)
        return name
    root=add('Base',(0,0,-12),(0,0,-8.8),'','base')
    for j in range(5):
        cast=throw and j in [0,4]
        R,T,Z,p,s=path(j,cast)
        if closed:
            lengths=[(v-u).length for u,v in zip(p,p[1:])]
            for i,degrees in enumerate([80,80,85,106,120,136,153,167],1):
                p[i]=p[i-1]+lengths[i-1]*(R*cos(radians(degrees))+Z*sin(radians(degrees)))
        prefix='ABCDE'[j]+'.'
        add(prefix+'Mouth',R*7-Z*6.5,(R*7+Z*(math.hypot(5.65,6.95)-6.5) if closed else R*1.35+Z*.45),root,'mouth')
        prev=root
        for i in range(1,9):
            prev=add(prefix+'Axis'+str(i),p[i-1],p[i],prev,'axis')
        for side in [-1,1]:
            outline=[(prefix+'Axis1',0)]
            for i in range(2,8):
                inner=side*s<0
                name=prefix+('L' if side>0 else 'R')+str(i)
                parent=prefix+'Axis'+str(i)
                u=p[i]
                for k,frac in enumerate([1] if i<5 else [.54,.46]):
                    # A moving rim folds independently of the wider pad.
                    d=T*side
                    pitch=[0,0,-10,-14,-13,-6,9,10,0][i]+k*5
                    if closed:
                        yaw=radians([0,0,2,12,16,19,23,33,0][i]+k*4)
                        d=T*side*cos(yaw)+R*sin(yaw)
                        pitch=[0,0,0,0,-3,-9,-18,-28,0][i]-5*k
                    if cast:
                        yaw=[0,0,24,13,5,-4,-12,-16,0][i]
                        if inner:yaw=[0,0,-41,-45,-42,-38,-18,-5,0][i]
                        d=V((-s*sin(radians(yaw)),cos(radians(yaw)),0))*side
                        if inner:
                            pitch=([0,0,23,31,30,-18,-26,-20,0] if not k else
                                   [0,0,0,0,0,-4,-4,-2,0])[i]
                        else:
                            pitch=[0,0,-4,-5,2,8,19,30,0][i]+k*14
                    v=u+(d*cos(radians(pitch))+Z*sin(radians(pitch)))*(width[i]*frac)
                    key=name+('.Edge' if k else '.Pad')
                    parent=add(key,u,v,parent,'edge' if k else 'pad')
                    u=v
                    if k==0 and i>=5:
                        if i==5: seam=[(prefix+'Axis4',1)]
                        seam.append((key,1))
                outline.append((parent,1))
            end=(prefix+'Axis8',1)
            wires.extend([outline+[end],seam+[end]])
    for stem,t in [('Mouth',1),('Mouth',0),('Axis1',0)]:
        wires.append([(c+'.'+stem,t) for c in 'ABCDEA'])
    return bones,wires
rest,wires=blueprint(False)
goal,_=blueprint(True)
folded,_=blueprint(closed=True)
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='CENTIMETERS'
    sc.frame_start=1; sc.frame_end=3; sc.render.fps=1
    def new(name,data):
        o=bpy.data.objects.new(name,data); sc.collection.objects.link(o);return o
    arm=bpy.data.armatures.new('M6-1 • 5 × 26')
    rig=new('Хлопун • скелет',arm)
    rig.show_in_front=True; arm.display_type='OCTAHEDRAL'
    bpy.context.view_layer.objects.active=rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n,(a,b,par,kind) in rest.items():
        bone=arm.edit_bones.new(n); bone.head=a*.01; bone.tail=b*.01
        if par:
            bone.parent=arm.edit_bones[par]
            bone.use_connect=(a-rest[par][1]).length<1e-5
    bpy.ops.object.mode_set(mode='OBJECT')
    groups={k:arm.collections.new(v) for k,v in zip(['base','mouth','axis','pad','edge'],
        ['00 • Опора','01 • Зев','02 • Продольные цепи','03 • Боковые ветви','04 • Гибкий край'])}
    for n,(_,_,_,kind) in rest.items():
        b=arm.bones[n];groups[kind].assign(b); rig.pose.bones[n].select=False
        b.color.palette='CUSTOM'
        b.color.custom.normal={'axis':(.98,.62,.22),'pad':(.24,.80,.78),'edge':(1,.32,.24),
                               'mouth':(.74,.49,.89),'base':(.83,.88,.90)}[kind]
        b.color.custom.select=(1,.95,.58); b.color.custom.active=(1,1,1)
    for frame,src,title in [(1,rest,'Покой'),(2,goal,'Вынос пары A + E'),(3,folded,'Сведение • видно ложе')]:
        sc.frame_set(frame)
        sc.timeline_markers.new(title,frame=frame)
        for n,(a,b,par,kind) in src.items():
            pb=rig.pose.bones[n]
            ra,rb=rest[n][:2]
            rot=(rb-ra).rotation_difference(b-a)
            mat=rot.to_matrix().to_4x4() @ pb.bone.matrix_local
            mat.translation=a*.01
            pb.matrix=mat
            bpy.context.view_layer.update()
            pb.keyframe_insert(data_path='rotation_quaternion',frame=frame)
    for layer in rig.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:k.interpolation='CONSTANT'
    def mesh(name,verts,edges,faces):
        m=bpy.data.meshes.new(name)
        m.from_pydata([V(v)*.01 for v in verts],edges,faces)
        m.update();o=new(name,m);o.hide_select=True
        return o
    verts=[];groups={};edges=[]
    for line in wires:
        for i,(n,t) in enumerate(line):
            if i:edges.append((len(verts)-1,len(verts)))
            groups.setdefault(n,[]).append(len(verts));verts.append(rest[n][t])
    wire=mesh('Тонкий контур • без обшивки',verts,edges,[])
    for n,idx in groups.items():wire.vertex_groups.new(name=n).add(idx,1.,'REPLACE')
    wire.modifiers.new('Follow','ARMATURE').object=rig
    wire.show_in_front=True;wire.color=(.3,.7,.74,1)
    count=100; rings=[x*.5 for x in range(1,69)]
    stone=[(0,0,depth(0,0))];faces=[]
    for i,r in enumerate(rings):
        for j in range(count):
            a=2*pi*j/count; stone.append((r*cos(a),r*sin(a),depth(r,a)))
            n=1+i*count+j; m=1+i*count+(j+1)%count
            faces.append((n-count,n,m,m-count) if i else (0,n,m))
    bed=mesh('Ложе • пять выемок',stone,[],faces)
    bed.color=(.13,.185,.21,1)
    for f in bed.data.polygons:f.use_smooth=True
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active; view=sp.region_3d
            view.view_rotation=V((.65,-.95,1.78)).to_track_quat('Z','Y')
            view.view_perspective='ORTHO';view.view_location=(0,0,-.02);view.view_distance=1.03
            sp.clip_start=.001;sp.overlay.show_floor=False;sp.overlay.show_axis_x=False
            sp.overlay.show_axis_y=False;sp.overlay.show_cursor=False;sp.overlay.show_relationship_lines=False
            sp.shading.color_type='OBJECT';sp.shading.show_cavity=True
    sc.frame_set(1)
    bpy.ops.object.mode_set(mode='POSE')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'ClapperFrame.blend'))
if '--check' not in sys.argv:build()


def check():
    sc=bpy.context.scene
    rig,= [o for o in sc.objects if o.type=='ARMATURE']
    bed,= [o for o in sc.objects if o.type=='MESH' and len(o.data.polygons)]
    wire,= [o for o in sc.objects if o.type=='MESH' and not len(o.data.polygons)]
    assert len(rig.pose.bones)==136 and len(bed.data.polygons)==6800
    assert len([b for b in rig.pose.bones if not b.parent])==1
    def clearance(p):
        hit,loc,_,_=bed.ray_cast((p.x*.01,p.y*.01,1),(0,0,-1))
        assert hit
        return p.z-100*loc.z
    assert clearance(V((0,0,-13)))<-.4
    planes=[];worst=0;worst_l=0
    for fr,reference in [(1,rest),(2,goal),(3,folded)]:
        sc.frame_set(fr); bpy.context.view_layer.update()
        data={}; margins=[]
        def test(name,a,b):
            margins.append((min(clearance(a.lerp(b,i/24)) for i in range(25)),name))
        for b in rig.pose.bones:
            n=b.name;a=b.head*100;v=b.tail*100; A,B,par,k=reference[n]
            worst=max(worst,(a-A).length,(v-B).length)
            worst_l=max(worst_l,abs((a-v).length-100*b.bone.length))
            assert (b.parent.name if b.parent else '')==par
            test(n,a,v);data[n]=[list(a),list(v),par,k]
        geo=wire.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        current=[v.co*100 for v in geo.vertices]
        for z,(n,t) in zip(current,[pt for line in wires for pt in line],strict=True):
            worst=max(worst,(z-V(data[n][t])).length)
        for e in geo.edges:
            test('wire'+str(e.index),*[current[i] for i in e.vertices])
        print('POSE',fr,'cm above bed',sorted(margins)[:7], 'min rim',min(x for x in margins if 'Edge' in x[1]))
        if fr==3:
            for n,(a,b,par,k) in data.items():
                if k not in ('edge','pad'):continue
                theta=pi/5*(1+2*'ABCDE'.index(n[0]))
                dev=abs(math.remainder(math.atan2(b[1],b[0])-theta,2*pi))
                assert dev<pi/5,n
        planes.append({'bones':data,'bed_gap':min(margins)[0]})
    print('max errors in mm / position, length',worst*10,worst_l*10)
    assert worst<.002 and worst_l<.001
    assert all(f['bed_gap']>.01 for f in planes)
    layout={'pose':planes,'wires':wires,'floor':floor,'stone':[list(v.co*100) for v in bed.data.vertices]}
    (out/'Measured.json').write_text(json.dumps(layout),encoding='utf8')
if '--check' in sys.argv:check()
