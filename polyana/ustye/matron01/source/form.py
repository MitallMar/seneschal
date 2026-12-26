"""M2-3 deformation profiles. Work in metres at the M2-1 rig's normalised scale."""
from pathlib import Path
import math,json
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import sin,cos,pi,exp
CFG=json.loads((Path(__file__).parent/'profile.json').read_text(encoding="utf-8-sig"))
SIZE=CFG['length']/CFG['donor_length']
S=CFG["mass_shape"]
UP=CFG["withers"]/SIZE-CFG["donor_withers"]

def ramp(a,b,x):
    u=min(1.,max(0.,(x-a)/(b-a)))
    return u*u*(3.-2*u)

def bell(x,c,w):return exp(-((x-c)/w)**2)

def shape(key,p,blade=0):
    x,y,z=p
    k=key.split('.')[0]
    side=-1 if x<0 else 1
    t=ramp(-.142,.196,y)*ramp(.775,.54,y)
    h=ramp(.545,.735,y)
    if k in ('Head','Jaw','Ear'):t=0;h=1
    if k in ('Body','Head','Jaw','Ear','Ridge'):
        rear=bell(y,-.39,.225)
        w=1+(S['chest']-1)*t+(S['head']-1)*h+(S['rear']-1)*rear
        zi=z+t*(UP*ramp(.68,1.04,z)-S["belly_drop"]*ramp(.765,.465,z))+h*.105*(z-.81)
        w+=.085*t*bell(z,.68,.14)
        if k=='Ridge':
            w+=.175
            zi+=.012*ramp(.025,.219,y)
        if k=='Body' and y<-.54:
            u=ramp(-.56,-1.16,y)
            w=1+(S['tail']-1)*ramp(-.55,-.77,y)
            zi=z-.066*sin(u*pi)+.031*u*u
        if k=='Ear':
            zi+=.035*ramp(.813,1.051,z)
        return Vector((x*w,y,zi))
    if k=='Plate':
        # The three original shoulder leaves have different roles. A forward
        # visor, second cutting edge and a lower guard leave an open ear channel.
        if blade==0:
            s=ramp(.41,.636,y)
            a=ramp(.352,.095,y)
            xx=side*(abs(x)*1.39+.015+.010*s+.021*a)
            return Vector((xx,y+.172*s-.013*a,z+.033-.083*s+.072*a+.22*(z-.965)))
        if blade==1:
            s=ramp(.277,.504,y)
            a=ramp(.274,.056,y)
            return Vector((x*1.49-side*(.051+.048*s),y+.294*s+.041*a,z+.031-.119*s+.020*a+.44*(z-.93)))
        s=ramp(.328,.58,y)
        return Vector((x*1.378-side*(.005+.065*s),y+.174*s,z+.029-.069*s+.28*(z-.825)))
    if k in ('Fore','PawFore','Hind','PawHind'):
        front='Fore' in k
        center=.158 if front else .150
        spread=S['fore_base'] if front else S['hind_base']
        low=ramp(.33,.096,z)
        base=side*center*spread+(x-side*center)*S["paw"]
        upper=1+(.295+.099*ramp(.3,.75,z) if front else .136)
        x_new=x*upper*(1-low)+base*low
        if front:
            return Vector((x_new,y+.166*(y-.309)*ramp(.23,.71,z)+.12*(y-.355)*bell(z,.228,.136),z+.033*ramp(.704,.94,z)))
        return Vector((x_new,y+.044*(y+.402)*ramp(.34,.74,z),z+.015*ramp(.56,.8,z)))
    raise ValueError(key)

def adapt_rest(r):
    # The same transformation is evaluated at surface landmarks and joint centres.
    table={'scap':'Fore','shoulder':'Fore','elbow':'Fore','wrist':'Fore','fball':'Fore','ftoe':'Fore',
           'hip':'Hind','knee':'Hind','hock':'Hind','hball':'Hind','htoe':'Hind',
           'ear':'Ear','head':'Head','nose':'Head','jaw':'Jaw','chin':'Jaw','fang':'Head'}
    for k in list(r):
        r[k]=shape(table.get(k,'Body'),r[k])
    r['chest'].z+=.014
    r['neck'].z+=.009
    r['pelvis'].z+=.005

def islands(me):
    table=[[] for v in me.vertices]
    for e in me.edges:
        a,b=e.vertices;table[a].append(b);table[b].append(a)
    seen=set()
    for i in range(len(table)):
        if i in seen:continue
        queue=[i];group=[]
        while queue:
            j=queue.pop()
            if j in seen:continue
            seen.add(j);group.append(j);queue.extend(table[j])
        yield group

def morph(o,scale):
    verts=o.data.vertices
    if o.name.startswith("Plate"):
        blocks=sorted(islands(o.data),key=lambda ids:max(verts[i].co.z for i in ids),reverse=True)
        assert len(blocks)==3
        for blade,ids in enumerate(blocks):
            for i in ids:
                verts[i].co=shape(o.name,verts[i].co/scale,blade)*scale
    else:
        for v in verts:v.co=shape(o.name,v.co/scale)*scale
    o.data.update()

class Features:
    def __init__(self):
        self.vertices=[];self.faces=[];self.tex=[];self.parent=[]
    def tube(self,levels,joint,closed=False):
        first=len(self.vertices)
        n=len(levels[0])
        for j,row in enumerate(levels):
            assert len(row)==n
            self.vertices.extend(row);self.parent.extend([joint]*n)
            if j:
                for k in range(n):
                    a=first+(j-1)*n+k;b=first+(j-1)*n+((k+1)%n)
                    self.faces.append((a,b,b+n,a+n))
                    self.tex.append([(k/n,(j-1)/(len(levels)-1)),((k+1)/n,(j-1)/(len(levels)-1)),((k+1)/n,j/(len(levels)-1)),(k/n,j/(len(levels)-1))])
        for j in (0,len(levels)-1):
            start=first+j*n
            middle=len(self.vertices)
            self.vertices.append(tuple(np.mean(np.array(levels[j]),axis=0)))
            self.parent.append(joint)
            for k in range(n):
                self.faces.append((start+k,start+(k+1)%n,middle))
                self.tex.append([(.5+.47*cos(2*pi*q/n),.5+.47*sin(2*pi*q/n)) for q in (k,k+1)]+[(.5,.5)])
    def crest(self):
        # Broken keratin stump sunk into the leading scales and into the withers.
        seg=46
        rows=[]
        for r,lift in [(1.04,-.075),(1.0,-.013),(.95,-.001),(.78,.005),(.61,-.005),(.38,-.009),(.11,-.012)]:
            row=[]
            for j in range(seg):
                a=j*2*pi/seg
                t=1+.08*sin(5*a)+.035*sin(11*a+.2)
                chip=.012*sin(3*a+.2)+.007*cos(6*a)+.004*sin(14*a)-.022*max(0,cos(a-.19))**10
                z=1.119+lift+chip*r+.020*r*cos(a+.5)-.022*r*max(0,sin(a))**4
                row.append((.091*cos(a)*r*t+.014*(1-r),.244+.055*sin(a)*r*t+.013*cos(a)*r,z))
            rows.append(row)
        self.tube(rows,'Chest')
    def scar(self,head):
        me=head.data
        # Project a shallow, jagged scar onto the cheek. No floating decal plane.
        pts=[v.co/SIZE for v in me.vertices]
        me.calc_loop_triangles()
        bvh=BVHTree.FromPolygons(pts,[list(t.vertices) for t in me.loop_triangles],all_triangles=True)
        rows=[]
        for j in range(19):
            u=j/18.
            y=.758+.102*u+.0025*sin(u*32.)
            z=.818-.080*u+.0025*sin(u*55)
            radius=.001+.0082*sin(pi*u)**.52*(.84+.19*sin(46*u))
            hit=bvh.ray_cast(Vector((-.26,y,z)),Vector((1,0,0)))[0]
            assert hit is not None,(y,z)
            row=[]
            for k in range(9):
                a=2*pi*k/9
                row.append((hit.x+.0005-radius*cos(a),y+radius*.67*sin(a),z+radius*.75*sin(a)))
            rows.append(row)
        self.tube(rows,'Head')
    def create(self,rig,material,uv_name):
        me=bpy.data.meshes.new("Broken crest and scar")
        me.from_pydata([Vector(p)*SIZE for p in self.vertices],[],self.faces);me.update()
        uv=me.uv_layers.new(name=uv_name)
        for f,coords in zip(me.polygons,self.tex):
            for k,pos in zip(f.loop_indices,coords):uv.data[k].uv=pos
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
        me.materials.append(material)
        ob=bpy.data.objects.new("Features",me);bpy.context.collection.objects.link(ob)
        ob.parent=rig
        for name in sorted(set(self.parent)):
            g=ob.vertex_groups.new(name=name)
            g.add([j for j,t in enumerate(self.parent) if t==name],1.,'REPLACE')
        return ob
