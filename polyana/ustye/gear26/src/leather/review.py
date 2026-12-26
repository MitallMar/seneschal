"""Reopen the delivered GLBs, inspect the UV/PBR payload, measure belt clearance and photograph them."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import struct
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def light(name, pos, center, energy, size, color):
    data = bpy.data.lights.new(name, 'AREA')
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    data.energy = energy
    data.size = size
    data.shape = 'DISK'
    data.color = color
    obj.location = pos
    aim(obj, center)


def studio(samples, res):
    s = bpy.context.scene
    for o in list(s.objects):
        if o.type in {'CAMERA', 'LIGHT'}:
            bpy.data.objects.remove(o, do_unlink=True)
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    s.render.resolution_percentage = 100
    s.render.resolution_x = s.render.resolution_y = res
    s.render.film_transparent = True
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = -.49
    w = bpy.data.worlds.new('Studio sky')
    if not w.node_tree:
        w.use_nodes = True
    w.node_tree.nodes.get('Background').inputs[0].default_value = (.58, .69, .81, 1)
    w.node_tree.nodes.get('Background').inputs[1].default_value = .38
    s.world = w
    cam = bpy.data.cameras.new('Inspection')
    ob = bpy.data.objects.new(cam.name, cam)
    s.collection.objects.link(ob)
    s.camera = ob
    cam.type = 'ORTHO'
    cam.clip_start = .01
    cam.clip_end = 10
    light('Main', (.58, .67, .81), (0, .05, 0), 24, .69, (1, .9, .78))
    light('Fill', (-.63, .51, .28), (0, .05, 0), 8, .53, (.8, .88, 1))
    light('Edge', (-.24, -.54, .69), (0, .05, .06), 25, .48, (1, .89, .74))
    light('Return', (.31, -.62, .14), (0, .05, 0), 8, .57, (.9, .92, 1))
    return s


def photograph(s, path, center, delta, scale):
    cam = s.camera
    cam.location = Vector(center) + Vector(delta)
    cam.data.ortho_scale = scale
    aim(cam, center)
    bpy.context.view_layer.update()
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def inspect(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False)
    verts, tris, uv_faults, small = [], [], 0, 0
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for ob in meshes:
        me = ob.data
        me.calc_loop_triangles()
        start = len(verts)
        verts.extend(ob.matrix_world @ q.co for q in me.vertices)
        uv = me.uv_layers.active.data
        for t in me.loop_triangles:
            tris.append(tuple(start + k for k in t.vertices))
            a, b, c = (uv[k].uv for k in t.loops)
            if abs((b - a).cross(c - a)) < 1e-12:
                uv_faults += 1
            if t.area < 1e-12:
                small += 1
    low, high = [list(map(fn, zip(*verts))) for fn in (min, max)]
    raw = path.read_bytes()
    json_size = struct.unpack_from('<I', raw, 12)[0]
    root = json.loads(raw[20:20+json_size])
    assert len(root['images']) == 3 and all('bufferView' in img for img in root['images'])
    assert not any('uri' in b for b in root['buffers'])
    assert all('TEXCOORD_0' in q['attributes'] for m in root['meshes'] for q in m['primitives'])
    assert all('TANGENT' in q['attributes'] for m in root['meshes'] for q in m['primitives'])
    material = root['materials'][0]
    pbr = material['pbrMetallicRoughness']
    uses = [pbr['baseColorTexture'],pbr['metallicRoughnessTexture'],material['normalTexture']]
    assert len({root['textures'][u['index']]['source'] for u in uses}) == 3
    assert not any(u.get('texCoord',0) != 0 for u in uses)
    data = dict(file=path.name, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                meshes=len(meshes), tris=len(tris), vertices=len(verts), uv_faults=uv_faults,
                tiny_triangles=small, low=low, high=high, maps=len(root['images']),
                material_count=len(root['materials']), external_uris=0)
    if path.stem.startswith('EQ34'):
        # A continuous 40 x 4 mm strap through both keepers. Minimal clearance on 45 lines.
        bvh = BVHTree.FromPolygons(verts, tris, all_triangles=True)
        lines, blocked = 0, []
        for iy in range(5):
            for iz in range(9):
                y, z = .007 + .001 * iy, .014 + .005 * iz
                hit = bvh.ray_cast((-.15, y, z), (1, 0, 0), .3)[0]
                lines += 1
                if hit is not None:
                    blocked.append(list(hit))
        data.update(belt_test_lines=lines, belt_hits=blocked)
        assert not blocked
    assert not uv_faults and not small
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--samples', type=int, default=14)
    parser.add_argument('--size', type=int, default=880)
    parser.add_argument('--ids', nargs='+', default=['E21', 'EQ34'])
    parser.add_argument('--views', nargs='+', default=['front', 'back', 'detail'])
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(exist_ok=True, parents=True)
    for tag in args.ids:
        result = inspect(args.assets / (tag+'.glb'))
        (args.out/(tag+'.json')).write_text(json.dumps(result, indent=2), encoding='utf-8')
        print('CHECK', json.dumps(result))
        if args.views == ['none']:
            continue
        s = studio(args.samples, args.size)
        center = tuple((a+b)*.5 for a,b in zip(result['low'], result['high']))
        scale = .60 if tag.startswith('E21') else .25
        for view in args.views:
            pos, target, span = {
                'front': ((.42, 1, .26), center, scale),
                'icon': ((.43, 1, .08) if tag.startswith('E21') else (-.235, 1, .139),
                         center,scale*.93),
                'back': ((-.38, -1, .18), center, scale),
                'profile': ((-1, .12, .08), center, scale),
                'top': ((.24, .62, 1.65), center, scale),
                'detail': ((.24, 1, .21), (0, .19, .01) if tag.startswith('E21') else (-.046, .075, -.015), scale * .36),
                'plain': ((0, 1, 0), center, scale),
            }[view]
            photograph(s, args.out/(tag+'-'+view+'.png'), target, pos, span)
