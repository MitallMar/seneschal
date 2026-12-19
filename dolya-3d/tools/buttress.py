"""Blender 5.2, factory startup. Arguments after -- are art directory and GLB."""
from math import cos, sin, sqrt
from pathlib import Path
from random import Random
import sys

import bmesh
import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

def start(seed):
    global rng, scene
    rng = Random(seed)
    noise.seed_set(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    bpy.context.preferences.filepaths.save_version = 0


def slab(cx, cy, rx, ry, foot, crown, taper, rake, dip):
    """Fracture planes run up the bed. Break off the shoulders above the ledge."""
    cloud = []
    cuts = [(1, .47), (.62, 1), (-.54, 1), (-1, .46),
            (-1, -.64), (-.51, -1), (.68, -1), (1, -.62)]
    for x, y in cuts:
        x *= rx * rng.uniform(.82, 1.08)
        y *= ry * rng.uniform(.79, 1.11)
        for z, size in [(foot, 1), (crown-rng.uniform(.22, 1.08), taper),
                        (crown, taper*rng.uniform(.57, .92))]:
            h = z + x * dip + y * .14 + rng.uniform(-.12, .12)
            cloud.append(bm.verts.new((cx + x*size + rake*h,
                                       cy + y*size - .045*h, h)))
    result = bmesh.ops.convex_hull(bm, input=cloud)
    for v in cloud:
        if v.is_valid and not v.link_faces:
            bm.verts.remove(v)


def build(name, beds, glb):
    global bm
    bpy.ops.object.select_all(action='DESELECT')
    bm = bmesh.new()
    for bed in beds:
        slab(*bed)

    mesh = bpy.data.meshes.new("Split slate")
    bm.to_mesh(mesh)
    bm.free()
    rock = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(rock)
    rock.select_set(True)
    bpy.context.view_layer.objects.active = rock
    mesh.remesh_voxel_size = .084
    bpy.ops.object.voxel_remesh()
    mesh = rock.data
    for v in mesh.vertices:
        x, y, z = v.co
        # Correlated displacement keeps the lips of fissures together.
        p = Vector((x+.14*z, y, z+.28*x-.14*y))
        v.co += (.20*noise.noise_vector(p*.72, noise_basis='PERLIN_NEW')
                 + .061*noise.noise_vector(p*1.94, noise_basis='PERLIN_NEW')
                 + .016*noise.noise_vector(p*4.5, noise_basis='PERLIN_NEW'))
        if name == 'Buttress':
            v.co.z = max(v.co.z, -0.78)
    mesh.update()
    for kind in ['SMOOTH', 'DECIMATE']:
        mod = rock.modifiers.new(kind, kind)
        if kind == 'SMOOTH':
            mod.iterations = 7
        else:
            mod.ratio = 6200 / (2 * len(mesh.polygons))
            mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)

    bm = bmesh.new()
    bm.from_mesh(rock.data)
    bm.normal_update()
    for edge in bm.edges:
        edge.smooth = edge.calc_face_angle(0) < .37
    for face in bm.faces:
        face.smooth = True
    assert all(e.is_contiguous for e in bm.edges) and bm.calc_volume(signed=True) > 0
    tree = BVHTree.FromBMesh(bm)
    assert not any(i != j for i, j in tree.overlap(tree)), 'Intersecting triangles'
    # Short range sky visibility, exported as a linear vertex attribute for Godot.
    ao = bm.verts.layers.float_color.new("Shelter")
    rays = []
    for i in range(80):
        z = (i+.5)/40-1
        r = sqrt(1-z*z)
        rays.append(Vector((r*cos(2.4*i), r*sin(2.4*i), z)))
    for v in bm.verts:
        origin = v.co + .024*v.normal
        hits = sum(tree.ray_cast(origin, d, 1.65)[0] is not None
                   for d in rays if d.dot(v.normal) > .08)
        shade = max(.16, 1-hits/32)
        v[ao] = (shade, shade, shade, 1)
    bm.to_mesh(rock.data)
    bm.free()
    rock.data.color_attributes.active_color_index = 0
    mat = bpy.data.materials.get("Slate") or bpy.data.materials.new("Slate")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (.198, .247, .29, 1)
    bsdf.inputs["Roughness"].default_value = .82
    rock.data.materials.append(mat)
    print("Size", rock.dimensions, "faces", len(rock.data.polygons))
    bpy.ops.export_scene.gltf(filepath=str(glb), use_selection=True,
                              export_vertex_color='NAME', export_vertex_color_name='Shelter',
                              export_all_vertex_colors=False, export_yup=True)
    return rock


def studio(count):
    mat = bpy.data.materials["Slate"]
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    # Local preview of the beds for editing. Godot keeps its own world-space shader.
    def node(kind, x, y):
        n = mat.node_tree.nodes.new('ShaderNode' + kind)
        n.location = x, y
        return n


    link = mat.node_tree.links.new
    coords = node('TexCoord', -1170, 60)
    stretch = node('VectorMath', -965, 60)
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (.86, .86, 3.6)
    link(coords.outputs["Object"], stretch.inputs[0])
    beds = node('TexNoise', -740, 60)
    beds.inputs["Scale"].default_value = 2.45
    beds.inputs["Detail"].default_value = 6
    beds.inputs["Roughness"].default_value = .64
    beds.inputs["Distortion"].default_value = .24
    link(stretch.outputs[0], beds.inputs[0])
    ramp = node('ValToRGB', -505, 100)
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = .28, (.028, .047, .074, 1)
    stops[1].position, stops[1].color = .72, (.26, .255, .222, 1)
    stops.new(.56).color = (.124, .161, .19, 1)
    link(beds.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], bsdf.inputs["Base Color"])
    bump = node('Bump', -443, -195)
    bump.inputs["Strength"].default_value = .36
    bump.inputs["Distance"].default_value = .077
    link(beds.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])

    # A working view for F12. Only the selected mesh went into the GLB.
    scene.world = bpy.data.worlds.new("Cavern")
    scene.world.color = (.025, .04, .065)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 950
    scene.render.resolution_percentage = 100
    target = Vector((0, 0, 3.5))
    for index in range(count):
        center = Vector(((index-(count-1)/2)*11,0,0))
        for name, pos, color, power in [
            ('Key', (-5, -7, 12), (1, .84, .67), 2150),
            ('Rim', (3, 5, 9), (.55, .82, 1), 2650),
            ('Fill', (6, -6, 4), (.58, .77, 1), 540),
        ]:
            lamp = bpy.data.lights.new(name, 'AREA')
            lamp.energy, lamp.color, lamp.size = power, color, 5
            obj = bpy.data.objects.new(name, lamp)
            scene.collection.objects.link(obj)
            obj.location = Vector(pos)+center
            obj.rotation_euler = (target+center-obj.location).to_track_quat('-Z', 'Y').to_euler()
            obj.hide_set(True)
    cam = bpy.data.objects.new("Profile", bpy.data.cameras.new("Profile"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 13.6
    cam.location = (6, -16, 10)
    cam.rotation_euler = (target-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.hide_set(True)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active.region_3d
            view.view_location = target
            view.view_distance = 15
            view.view_rotation = cam.rotation_euler.to_quaternion()
    if count > 1:
        cam.location = (3,-52,26)
        cam.rotation_euler = (target-cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = 11*count
        scene.render.resolution_x = 2000
        scene.render.resolution_y = 500
        view.view_distance = 36
        view.view_rotation = cam.rotation_euler.to_quaternion()


if __name__ == "__main__":
    art, glb = map(Path, sys.argv[sys.argv.index("--") + 1:])
    start(1847)
    build("Buttress", [
        (-.1, .1, 3.65, 1.95, -1.32, 4.65, .88, -.09, -.32),
        (-1.05, .13, 1.91, 1.61, -.9, 8.04, .84, -.14, -.29),
        (-2.85, .17, 1.04, 1.82, -.92, 6.33, .71, -.13, .14),
        (1.08, .54, 1.6, 1.6, -.81, 6.52, .9, -.17, -.28),
        (2.51, -.21, 1.29, 1.47, -.97, 4.34, .87, -.15, -.5),
        (3.45, .35, 1.04, 1.34, -.89, 2.56, .94, -.17, -.32),
        (-.8, -1.38, 1.1, .75, -.96, 5.91, .74, -.12, -.37),
        (-2.19, -1.39, .87, .87, -.91, 3.8, .83, -.16, -.22),
        (1.27, -1.12, 1.49, 1.1, -.89, 2.93, .95, -.26, -.21),
        (.3, -1.98, 1.04, .64, -.93, 1.57, .84, -.09, -.28),
        (-.43, 1.39, 2.06, 1.02, -.91, 4.86, .87, -.21, .29),
        (1.94, 1.38, .69, .98, -.93, 3.68, .68, -.12, -.34),
        (-3.29, .98, 1.11, 1.13, -.97, 2.63, .74, -.18, -.35),
    ], glb)
    studio(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(art / "Buttress.blend"))
