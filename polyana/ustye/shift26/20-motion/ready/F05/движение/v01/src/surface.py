"""Hand-lofted editable mesh, quads and polar caps. One atlas and a linear tint per corner."""
from math import cos,sin,pi,tau,sqrt
from mathutils import Vector as V, Quaternion as Q
import bpy, bmesh, json
from pathlib import Path
X=V((1,0,0)); Y=V((0,1,0)); Z=V((0,0,1))

def rgb(c):
    if not isinstance(c,str):return tuple(c)
    def srgb(v):return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    return tuple(srgb(v/255) for v in bytes.fromhex(c.removeprefix('#')))
def tint(c,k):
    return tuple(min(1,v*k) for v in rgb(c))
def blend(c1,c2,a):
    return tuple(u*(1-a)+v*a for u,v in zip(rgb(c1),rgb(c2)))
def expo(x,p):
    return (-1 if x<0 else 1)*abs(x)**p
def coordinates(v,up):
    w=V(v).normalized()
    if abs(w.dot(up))>.97:up=Y
    x=up.cross(w).normalized()
    return x,w.cross(x),w
def spin(v,axis,angle):
    return Q(axis,angle)@v

class Surface:
    def __init__(self,id):
        self.id=id
        self.pts=[]
        self.weights=[]
        self.polys=[]
        self.patches=[]
        self.colors=[]
        self.smooth=[]
        self.uv=[]
    def vertex(self,p,w):
        w=w(V(p)) if callable(w) else w
        if isinstance(w,str): w={w:1.}
        w={k:v for k,v in w.items() if v>1e-5}
        total=sum(w.values())
        assert total>0 and len(w)<=4, w
        self.pts.append(V(p))
        self.weights.append({k:v/total for k,v in w.items()})
        return len(self.pts)-1
    def loft(self,label,weight,color,start,rings,end,smooth=False):
        # Rings in CCW order seen from the positive longitudinal axis. UV edges are split at the first corner.
        n=len(rings[0]); first=len(self.pts)
        a=self.vertex(start,weight)
        grid=[[self.vertex(p,weight) for p in row] for row in rings]
        b=self.vertex(end,weight)
        p0=len(self.polys)
        half=0
        widths=[]
        for row in rings:widths.append(sum((p-q).length for p,q in zip(row,row[1:]+row[:1])))
        paths=[[V(start)]*n]+rings+[[V(end)]*n]
        for x,y in zip(paths,paths[1:]):
            half+=sum((p-q).length for p,q in zip(x,y))/n
        self.patches.append(dict(label=label,point=first,point_end=len(self.pts),face=p0,
                                 width=.65*max(widths)+.35*sum(widths)/len(widths),height=half))
        for j in range(len(grid)+1):
            v0=j/(len(grid)+1)
            v1=(j+1)/(len(grid)+1)
            for i in range(n):
                h=(i+1)%n; u0=i/n; u1=(i+1)/n
                if j==0:
                    face=(a,grid[0][h],grid[0][i])
                    uv=(((u0+u1)/2,v0),(u1,v1),(u0,v1))
                elif j==len(grid):
                    face=(grid[-1][i],grid[-1][h],b)
                    uv=((u0,v0),(u1,v0),((u0+u1)/2,v1))
                else:
                    face=(grid[j-1][i],grid[j-1][h],grid[j][h],grid[j][i])
                    uv=((u0,v0),(u1,v0),(u1,v1),(u0,v1))
                self.polys.append(face); self.uv.append(uv)
                self.colors.append([rgb(color(self.pts[p],j,i)) if callable(color) else rgb(color) for p in face])
                self.smooth.append(smooth)
        self.patches[-1]['face_end']=len(self.polys)
    def tube(self,label,w,c,a,b,profile,n=8,up=Z,p=.95,smooth=False,warp=None):
        a,b=V(a),V(b); u,v,d=coordinates(b-a,up)
        rings=[]
        for j,item in enumerate(profile):
            t,r,h,x,y,theta=(*item,*[0]*(6-len(item)))
            mid=a.lerp(b,t)+x*u+y*v
            rings.append([mid+r*expo(cos(tau*i/n+theta),p)*u+h*expo(sin(tau*i/n+theta),p)*v for i in range(n)])
            if warp:
                rings[-1]=[warp(pos,i,j) for i,pos in enumerate(rings[-1])]
        self.loft(label,w,c,a,rings,b,smooth)
    def oval(self,label,w,c,center,rad,n=10,m=6,rot=None,p=1.,smooth=True,warp=None):
        def place(i,j):
            angle=tau*i/n
            phi=pi*(j/m-.5)
            pt=V((expo(cos(angle),p)*expo(cos(phi),p)*rad[0],expo(sin(angle),p)*expo(cos(phi),p)*rad[1],expo(sin(phi),p)*rad[2]))
            if warp:pt=warp(pt,i,j)
            return V(center)+(rot@pt if rot else pt)
        rings=[[place(i,j) for i in range(n)] for j in range(1,m)]
        self.loft(label,w,c,place(0,0),rings,place(0,m),smooth)
    def cap_uv(self,n,row):
        # Split the carapace equator. Crown is a dedicated planar island.
        r=self.patches[-1]
        cut=r['face']+n*(row+1)
        top=dict(r,face=cut,label='shield_top',width=1.41,height=1.05,axis='local XY')
        r['face_end']=cut
        r['height']*=.53
        for i in range(r['face'],cut):
            self.uv[i]=[(u,v*(top['face_end']-r['face'])/(cut-r['face'])) for u,v in self.uv[i]]
        for i in range(cut,top['face_end']):
            self.uv[i]=[(self.pts[j].x/.94+.5,self.pts[j].y/.7+.5) for j in self.polys[i]]
        self.patches.append(top)
    def atlas(self):
        # Physical lengths measured in metres. Guarantee at least 8 pixels separation at 2048px.
        pad=10/2048
        pieces=sorted(self.patches,key=lambda r:-min(r['width'],r['height']))
        def pack(s):
            rows=[]
            for patch in pieces:
                w,h=sorted((patch['width']*s,patch['height']*s),reverse=True)
                ok=False
                for row in rows:
                    if row[0]+w+pad<=1:
                        row[0]+=w+pad
                        ok=True
                        break
                if not ok:
                    y=pad if not rows else rows[-1][1]+rows[-1][2]+pad
                    if y+h+pad>1 or w+2*pad>1:return False
                    row=[w+2*pad,y,h];rows.append(row)
                x,y=row[0]-w-pad,row[1]
                patch['box_uv']=[x,y,w,h]
                patch['turn']=patch['width']<patch['height']
            return True
        lo,hi=.001,4
        for _ in range(22):
            mid=.5*(lo+hi)
            if pack(mid):lo=mid
            else:hi=mid
        assert pack(lo)
        for k,r in enumerate(pieces):
            x,y,w,h=r['box_uv']
            for q in pieces[:k]:
                a,b,c,d=q['box_uv']
                assert x+w<a or a+c<x or y+h<b or b+d<y
            for i in range(r['face'],r['face_end']):
                self.uv[i]=[(x+w*(v if r['turn'] else u),y+h*(1-u if r['turn'] else v)) for u,v in self.uv[i]]
        return lo
    def build(self,rig,out):
        density=self.atlas()
        print('Atlas',len(self.patches),'patches,',int(density*2048),'px per metre at 2K')
        mesh=bpy.data.meshes.new(self.id+'_Surface')
        mesh.from_pydata(self.pts,[],self.polys)
        mesh.update()
        assert not mesh.validate(), 'invalid geometry'
        ob=bpy.data.objects.new(mesh.name,mesh)
        bpy.context.collection.objects.link(ob)
        ob.parent=rig
        md=ob.modifiers.new('Skin','ARMATURE');md.object=rig
        groups={b.name:ob.vertex_groups.new(name=b.name) for b in rig.data.bones}
        for i,weights in enumerate(self.weights):
            for name,w in weights.items():groups[name].add([i],w,'REPLACE')
        uv=mesh.uv_layers.new(name='Atlas')
        col=mesh.color_attributes.new(name='Pigment',type='BYTE_COLOR',domain='CORNER')
        for f in mesh.polygons:
            f.use_smooth=self.smooth[f.index]
            for i,j in enumerate(f.loop_indices):
                uv.data[j].uv=self.uv[f.index][i]
                col.data[j].color=(*self.colors[f.index][i],1.)
        mat=bpy.data.materials.new(self.id+'_Matte')
        mat.use_nodes=True
        nodes=mat.node_tree.nodes
        bs=nodes.get('Principled BSDF')
        bs.inputs['Roughness'].default_value=.79
        bs.inputs['Specular IOR Level'].default_value=.32
        cnode=nodes.new('ShaderNodeVertexColor');cnode.layer_name='Pigment'
        cnode.location=(-420,250)
        mat.node_tree.links.new(cnode.outputs['Color'],bs.inputs['Base Color'])
        mesh.materials.append(mat)
        if self.id in ('F01','F03'):
            shield=mat.copy();shield.name=self.id+'_Shield';mesh.materials.append(shield)
            for patch in self.patches:
                if patch['label'] in ('shield','shield_top'):
                    for index in range(patch['face'],patch['face_end']):mesh.polygons[index].material_index=1
        mesh.update()
        bm=bmesh.new();bm.from_mesh(mesh)
        counts=[sum(1 for e in bm.edges if not e.is_manifold),sum(1 for e in bm.edges if not e.is_contiguous)]
        print('Manifold / winding errors',counts,'volume',bm.calc_volume(signed=True),flush=True)
        assert not any(counts)
        bm.free()
        suffix='_'+self.id[4:] if self.id.startswith('F05_') else ''
        (out/('atlas'+suffix+'.json')).write_text(json.dumps(self.patches,indent=1),encoding='utf8')
        return ob
