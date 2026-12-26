"""Blender 5.2 mesh helpers. Source consists of separate closed, named elements.
All parts are built in application metres around the same handle origin.
"""
import math
from math import pi, sin, cos, radians
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector
from finish import Atlas

TAU = 2*pi


class Build:
    def __init__(self, item, low, root):
        self.item, self.low = item, low
        self.name = item+('_lod' if low else '')
        self.group = bpy.data.collections.new(self.name)
        bpy.context.scene.collection.children.link(self.group)
        self.atlas = Atlas(item)
        self.material = self.atlas.material(root, low)
        self.active = []

    def step(self, main, light):
        return light if self.low else main

    def mesh(self, name, verts, faces, panels, angle=36):
        geo = bpy.data.meshes.new(self.name+' · '+name)
        geo.from_pydata(verts, [], faces)
        geo.update()
        if isinstance(panels, str):
            panels = [panels]*len(faces)
        assert len(panels)==len(faces)
        bm = bmesh.new()
        bm.from_mesh(geo)
        slot = bm.faces.layers.int.new('facet')
        for f,j in zip(bm.faces,range(len(faces))):
            f[slot] = j
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        assert all(e.is_manifold for e in bm.edges), name+' is not closed'
        assert bm.calc_volume(signed=True)>0
        bm.to_mesh(geo)
        bm.free()
        geo.update()
        assert not geo.validate(verbose=False), name
        low = [min(v[d] for v in verts) for d in range(3)]
        span = [max(v[d] for v in verts)-low[d] for d in range(3)]
        uv = geo.uv_layers.new(name='Surface')
        order = [f.value for f in geo.attributes['facet'].data]
        geo.attributes.remove(geo.attributes['facet'])
        for poly,j in zip(geo.polygons, order):
            material = panels[j]
            n = poly.normal
            axis = max(range(3),key=lambda d: abs(n[d]))
            a,b = [(1,2), (0,2), (0,1)][axis]
            for li in poly.loop_indices:
                p = geo.vertices[geo.loops[li].vertex_index].co
                u,v = (p[a]-low[a])/span[a],(p[b]-low[b])/span[b]
                if material=='board' or material=='blade':
                    if material=='board':
                        u = (p.x+.248)/.496
                        v = (p.z+.443)/.708
                    else:
                        u = .5+p.x/.084
                        v = (p.z-.073)/.75
                    patch = 'front' if n.y < 0 else 'back'
                else:
                    patch = material
                uv.data[li].uv = self.atlas.uv(patch,u,v)
            poly.use_smooth = angle>0
        if angle>0:
            geo.set_sharp_from_angle(angle=radians(angle))
        geo.materials.append(self.material)
        obj = bpy.data.objects.new(geo.name,geo)
        self.group.objects.link(obj)
        self.active.append(obj)
        return obj

    def loft(self, name, rings, sides, cap=None, angle=36, closed=False):
        rows = len(rings)
        n = len(rings[0])
        verts = [tuple(x) for r in rings for x in r]
        assert len(verts)==rows*n
        faces, ids = [], []
        for i in range(rows if closed else rows-1):
            a, b = n*i, n*((i+1)%rows)
            for k in range(n):
                nxt = (k+1)%n
                faces.append((a+k,a+nxt,b+nxt,b+k))
                ids.append(sides(i,k) if callable(sides) else sides)
        if not closed:
            faces.extend((tuple(reversed(range(n))),tuple(range((rows-1)*n,rows*n))))
            if not cap:
                cap = (ids[0],ids[-1])
            ids.extend((cap,cap) if isinstance(cap,str) else cap)
        return self.mesh(name,verts,faces,ids,angle)

    def spin(self, name, center, profile, sides, n=24, axis=(0,-1,0), cap=None, angle=43):
        # (height along axis, radius [x, y]). A continuous surface of revolution.
        center = Vector(center)
        w = Vector(axis).normalized()
        u = Vector((1,0,0))
        v = w.cross(u).normalized()
        u = v.cross(w).normalized()
        rings = []
        for row in profile:
            h,rx,ry = row[0],row[1],row[-1]
            rings.append([center + w*h + rx*u*cos(TAU*j/n) + ry*v*sin(TAU*j/n) for j in range(n)])
        if isinstance(sides,(tuple,list)):
            slots = sides
            sides = lambda i,k: slots[i]
        return self.loft(name,rings,sides,cap=cap,angle=angle)

    def stud(self,name, center, r, axis, gold=False, n=None):
        slots = ['brass','gold','brass'] if gold else ['iron','edge','iron']
        if self.low:
            prof = [(-.30*r, .96*r),(.43*r, .78*r)]
            return self.spin(name,center,prof,slots[0],n or 6,axis,angle=70)
        prof = [(-.26*r, .94*r),(.20*r,r),(.56*r,.61*r)]
        return self.spin(name,center,prof,slots,n or 10,axis,cap=slots[0],angle=54)

    def grip(self, name, length, rx, ry, turns):
        axis = (0,0,1)
        n = self.step(14,8)
        if self.low:
            self.spin(name,(0,0,0),[(-length,rx*.93,ry*.93),(0,rx,ry),(length,rx,ry)],
                      'leather',n,axis,angle=65)
            return
        profile = [(-length,rx*.876,ry*.876),(-length*.7,rx*.88,ry*.88),
                   (0,rx*.92,ry*.92),(length*.5,rx*.908,ry*.908),(length,rx*.895,ry*.895)]
        self.spin(name+' · core',(0,0,0),profile,'shadow',n,axis,angle=40)
        # One continuous skew band. The extra turns end inside the ferrules.
        pitch = 2*length/turns
        band = [(-.485,.91),(-.49,.96),(-.42,1.009),
                (.31,1.004),(.485,.96),(.48,.905)]
        tags = ['shadow','lip','leather','leather','shadow','shadow']
        rings = []
        steps = int((turns+1.02)*n)+1
        for i in range(steps):
            t = i/(steps-1)
            phase = t*(turns+1.02)
            a = (phase-.12)*TAU
            ring = []
            for s,k in band:
                # Skew turns enter the ferrule with a reduced, monotonic pitch.
                z0 = -length + (phase+s-.51)*pitch
                za = abs(z0)
                z = math.copysign(min(za, length) + max(0.,za-length)*.18, z0)
                scale = (1.-.044*(z/length)**2+.02*z/length)*k
                ring.append((rx*scale*cos(a),ry*scale*sin(a),z))
            rings.append(ring)
        self.loft(name+' · binding',rings,lambda i,k: tags[k],cap='shadow',angle=53)

    def join_copy(self):
        bpy.ops.object.select_all(action='DESELECT')
        copies = []
        for o in self.active:
            dup = o.copy()
            dup.data = o.data.copy()
            bpy.context.scene.collection.objects.link(dup)
            dup.select_set(True)
            copies.append(dup)
        obj = copies[0]
        bpy.context.view_layer.objects.active = obj
        if len(copies)>1:
            bpy.ops.object.join()
        obj.name = self.name
        obj.data.name = self.name+'.Surface'
        return obj

    def export(self, out):
        obj = self.join_copy()
        tri = obj.modifiers.new('Triangulate for MikkTSpace','TRIANGULATE')
        tri.min_vertices = 4
        bpy.ops.object.modifier_apply(modifier=tri.name)
        obj.data.calc_loop_triangles()
        print('PROP', self.name, len(obj.data.loop_triangles),'triangles',len(self.active),'parts',
              [round(x,4) for x in obj.dimensions],flush=True)
        assert len(obj.data.materials)==1
        bpy.ops.export_scene.gltf(
            filepath=str(Path(out)/(self.name+'.glb')), export_format='GLB',
            export_apply=True, export_animations=False, export_yup=True, export_materials='EXPORT',
            export_image_format='AUTO', export_texcoords=True, export_normals=True,
            export_tangents=True, use_selection=True)
        bpy.data.objects.remove(obj,do_unlink=True)
        return self
