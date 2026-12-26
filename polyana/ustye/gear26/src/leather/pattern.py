"""Closed sewing patterns in millimetres. Blender world = metres about the two agreed anchors."""
from math import sin, cos, pi, sqrt, hypot, exp
import bmesh
import bpy
from mathutils import Vector
import numpy as np
from atlas import Chart, arrange, paint


def lin(a, b, intervals):
    return [a+(b-a)*t/intervals for t in range(intervals+1)]


def clamp(x, a=0, b=1):
    return min(b, max(a, x))


def g(x):
    return exp(-x*x)


def identity(p):
    return p


def metric_curve(path):
    dist = [0.]
    for (a,b), (x,y) in zip(path, path[1:]):
        dist.append(dist[-1]+hypot(x-a,y-b))
    return dist


def tangents(path, closed):
    result = []
    for i, (x, y) in enumerate(path):
        j = i-1 if i else (len(path)-2 if closed else 0)
        k = i+1 if i < len(path)-1 else (1 if closed else i)
        tx, ty = 0, 0
        for u, v in [(x-path[j][0],y-path[j][1]),(path[k][0]-x,path[k][1]-y)]:
            length = max(hypot(u,v),1.e-9)
            tx += u/length
            ty += v/length
        length = hypot(tx,ty)
        result.append((tx/length,ty/length))
    return result


class Pieces:
    def __init__(self, tag, lod):
        self.tag = tag
        self.lod = lod
        self.parts, self.charts = [], []
        self.start('base')

    def start(self, name, basis=identity):
        self.coords, self.ids, self.faces = [], {}, []
        self.parts.append((name, self.coords, self.faces))
        self.basis = basis

    def chart(self, w, h, kind, density=1., design=None):
        chart = Chart(w/1000, h/1000, kind, density, design)
        self.charts.append(chart)
        return chart

    def vi(self, p):
        key = tuple(round(float(c)*.001, 8) for c in self.basis(p))
        idx = self.ids.get(key)
        if idx is None:
            idx = len(self.coords)
            self.ids[key] = idx
            self.coords.append(key)
        return idx

    def face(self, points, chart, uv, smooth=True):
        indices = tuple(self.vi(q) for q in points)
        if len(set(indices)) != len(indices):
            raise ValueError(f'Coincident points on {self.parts[-1][0]}: {indices}, {points}')
        self.faces.append((indices, chart, [(u/1000,v/1000) for u, v in uv], smooth))

    def grid(self, points, chart, uv=None, smooth=True):
        if uv is None:
            uv = [[(i*1000*chart.w/(len(row)-1), j*1000*chart.h/(len(points)-1))
                   for i in range(len(row))] for j,row in enumerate(points)]
        for j in range(len(points)-1):
            for i in range(len(points[0])-1):
                group = [(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
                self.face([points[r][c] for r,c in group], chart,
                          [uv[r][c] for r,c in group], smooth)

    def sheet(self, top, under, main, uv=None, closed=False, edge='cut', back='under', thick=4):
        self.grid(top, main, uv)
        width, height = main.w*1000, main.h*1000
        self.grid(under, self.chart(width, height, back, .28))
        for i in [0,-1]:
            self.grid([[a[i],b[i]] for a,b in zip(top,under)], self.chart(thick, height, edge,.58), smooth=False)
            if not closed:
                self.grid([top[i],under[i]], self.chart(width, thick, edge,.62), smooth=False)

    def pillow(self, center, size, radius, steps, kind, warp=None, ink=None, density=1.):
        """A stitched soft box. All six surfaces use the same deformation at shared borders."""
        span = [s*.5 for s in size]
        def place(pt):
            box = [s*t for s,t in zip(span,pt)]
            core = [clamp(p, -h+radius, h-radius) for p,h in zip(box,span)]
            d = [p-q for p,q in zip(box,core)]
            m = max(sqrt(sum(t*t for t in d)),1.e-9)
            q = [p + radius*t/m + c for p,t,c in zip(core,d,center)]
            return q if warp is None else warp(*pt, *q)
        for k, i, j in [(1,0,2),(0,1,2),(2,0,1)]:
            for side in [1,-1]:
                grid = []
                coords = [0.,0.,0.]
                coords[k] = side
                for v in lin(-1,1,steps[j]):
                    coords[j] = v
                    row=[]
                    for u in lin(-1,1,steps[i]):
                        coords[i]=u
                        row.append(place(coords))
                    grid.append(row)
                ink_face = (ink or {}).get((k,side))
                d = density*(.55 if k==1 and side==-1 else (.76 if k>1 else 1.))
                self.grid(grid, self.chart(size[i], size[j], kind, d, ink_face))

    def ribbon(self, x, path, width, thick, kind, n=1, closed=False, bend=None, taper=None,
               ink=None, density=1.1, edge='cut', back='under'):
        """Centerline, progressing up the back wall then down the visible (+Y) face."""
        if closed and path[-1] != path[0]:
            path = list(path)+[path[0]]
        top, lower, uv = [], [], []
        distance = metric_curve(path)
        length = distance[-1]
        for j, ((y,z), (dy,dz), s) in enumerate(zip(path, tangents(path,closed), distance)):
            uvs, face, under = [], [], []
            for q in (lin(-1,1,n) if isinstance(n,int) else n):
                shift, dx = 0, q*width/2
                if taper:
                    dx, shift = taper(q, dx, s, length)
                offset = bend(q,dx,s,y,z) if bend else 0
                oy, oz = -dz, dy
                yy, zz = y + shift*dy + offset*oy, z + shift*dz + offset*oz
                uvs.append((width/2 + dx, s + shift))
                face.append((x+dx,yy+thick*oy*.5,zz+thick*oz*.5))
                under.append((x+dx,yy-thick*oy*.5,zz-thick*oz*.5))
            top.append(face)
            lower.append(under)
            uv.append(uvs)
        self.sheet(top, lower, self.chart(width,length,kind,density,ink), uv, closed, edge, back, thick)
        return length

    def tube(self, path, up, r, sections, kind, closed=False, density=.85):
        # Sweep an oval with a fixed reference normal along a planar path.
        path = [Vector(q) for q in path]
        if closed:
            path.append(path[0])
        axis = Vector(up).normalized()
        pts = []
        s = 0.
        for j, p in enumerate(path):
            if j:
                s += (p-path[j-1]).length
            a = path[j-1] if j else (path[-2] if closed else p)
            b = path[j+1] if j+1<len(path) else (path[1] if closed else p)
            direction = ((p-a).normalized()+(b-p).normalized()).normalized()
            side = direction.cross(axis).normalized()
            normal = side.cross(direction).normalized()
            rx,ry = r if isinstance(r, tuple) else (r,r)
            ring = [tuple(p+side*(rx*cos(t))+normal*(ry*sin(t))) for t in lin(0,2*pi,sections)[:-1]]
            pts.append(ring+[ring[0]])
        self.grid(pts,self.chart(pi*(rx+ry), s, kind,density))
        if not closed:
            for j in (0,-1):
                self.face(pts[j][:-1],self.chart(2*rx,2*ry,kind,.45),
                          [(rx*(1+cos(t)),ry*(1+sin(t))) for t in lin(0,2*pi,sections)[:-1]], False)

    def stud(self,x,y,z,r,kind='brass'):
        # Low domed rivet with a rim.
        self.tube([(x,y-1.6,z),(x,y+.6,z),(x,y+1.23,z)], (0,0,1), r, 8, kind)

    def buckle(self,x,y,z,w,h,bar,kind='brass'):
        # Bowed strap behind the frame is built into the corresponding ribbon.
        rw,rh = (w-bar)*.5, (h-bar)*.5
        rad = min(bar*.88,min(rw,rh)*.59)
        corners = [(rw-rad,rh-rad),(-rw+rad,rh-rad),(-rw+rad,-rh+rad),(rw-rad,-rh+rad)]
        path = []
        for j,(xx,zz) in enumerate(corners):
            for t in (lin(0,pi/2,3) if not self.lod else [pi*.25]):
                path.append((x+xx+rad*cos(t+pi*.5*j),y,z+zz+rad*sin(t+pi*.5*j)))
        self.tube(path,(0,1,0),(.5*bar,.53*bar),4 if self.lod else 8,kind,closed=True)
        if not self.lod:
            self.tube([(x,y+bar*.05,z+rh+bar*.22), (x,y+bar*.38,z+rh+bar*.15),
                       (x,y+bar*.54,z+rh-bar*.13), (x,y+bar*.42,z+rh*.62),
                       (x,y-bar*.45,z+rh*.33)], (1,0,0), bar*.39, 7,'pin')

    def make_object(self, side, directory, seed, no_paint=False):
        g = arrange(self.charts, side)
        if not no_paint:
            paint(self.charts, side, g, seed, directory, self.tag)
        mat = bpy.data.materials.new(self.tag+'_atelier')
        mat.use_nodes = True
        tree = mat.node_tree
        bsdf = tree.nodes.get('Principled BSDF')
        base_node = None
        bsdf.location = (510,340)
        tree.nodes.get('Material Output').location = (890,340)
        for i,name in enumerate(('base','normal','orm')):
            im = bpy.data.images.load(str(directory / (self.tag+'_'+name+'.png')))
            im.colorspace_settings.name = 'sRGB' if name=='base' else 'Non-Color'
            im.pack()
            n = tree.nodes.new('ShaderNodeTexImage')
            n.location = (-420,460-i*340)
            n.image = im
            if i==0:
                tree.links.new(n.outputs['Color'],bsdf.inputs['Base Color'])
                base_node = n
            elif i==1:
                normal = tree.nodes.new('ShaderNodeNormalMap')
                normal.location = (-20, 70)
                tree.links.new(n.outputs['Color'],normal.inputs['Color'])
                tree.links.new(normal.outputs['Normal'],bsdf.inputs['Normal'])
            else:
                separate = tree.nodes.new('ShaderNodeSeparateColor')
                separate.location = (-10,-185)
                tree.links.new(n.outputs['Color'],separate.inputs['Color'])
                tree.links.new(separate.outputs['Green'],bsdf.inputs['Roughness'])
                tree.links.new(separate.outputs['Blue'],bsdf.inputs['Metallic'])
        tree.nodes.active = base_node
        coord, fs, tex, smooth, groups = [], [], [], [], {}
        for name, points, faces in self.parts:
            start = len(coord)
            coord.extend(points)
            if points:
                groups[name] = list(range(start,len(coord)))
            for ids, chart, uv, sm in faces:
                fs.append(tuple(start+i for i in ids))
                smooth.append(sm)
                tex.extend(chart.uv(t) for t in uv)
        me = bpy.data.meshes.new(self.tag)
        me.from_pydata(coord,[],fs)
        me.materials.append(mat)
        uv_layer = me.uv_layers.new(name='Seams')
        uv_layer.data.foreach_set('uv',np.asarray(tex,dtype=np.float32).reshape(-1))
        for q, sm in zip(me.polygons,smooth):
            q.use_smooth = sm
        bm = bmesh.new()
        bm.from_mesh(me)
        ngons = [f for f in bm.faces if len(f.verts)>4]
        if ngons:
            bmesh.ops.triangulate(bm,faces=ngons)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bad = [v for v in bm.edges if not v.is_manifold]
        if bad:
            raise ValueError(f'{len(bad)} non-manifold edges. First {bad[0].verts[0].co} {bad[0].verts[1].co}')
        # Preserve the cut of strap edges and contact folds.
        for edge in bm.edges:
            a,b = edge.link_faces
            if not a.smooth or not b.smooth or a.normal.dot(b.normal)<.38:
                edge.smooth = False
        bm.to_mesh(me)
        bm.free()
        me.update()
        ob = bpy.data.objects.new(self.tag,me)
        bpy.context.scene.collection.objects.link(ob)
        for name, ids in groups.items():
            ob.vertex_groups.new(name=name).add(ids,1.,'REPLACE')
        me.calc_loop_triangles()
        print('MODEL', self.tag, len(me.vertices), len(me.loop_triangles), 'triangles')
        return ob
