"""Re-import a pair of finished hand props in a clean Blender. No writes to the assets."""

import bpy
import bmesh
import json
import struct
import sys
import math
from pathlib import Path
from hashlib import sha256
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def verify_glb_binary(path):
    with path.open('rb') as f:
        magic, version, declared, length, kind = struct.unpack('<4sIII4s', f.read(20))
        assert magic == b'glTF' and version == 2 and kind == b'JSON'
        assert path.stat().st_size == declared, 'incomplete glb'
        data = json.loads(f.read(length))
        nbytes, token = struct.unpack('<I4s', f.read(8))
        assert token == b'BIN\x00'
        binary = f.read(nbytes)
    map_sizes = []
    assert len(data['images']) == 3 and len(data['materials']) == 1
    for image in data['images']:
        assert 'bufferView' in image and 'uri' not in image, 'linked image'
        chunk = data['bufferViews'][image['bufferView']]
        pos = chunk.get('byteOffset', 0)
        png = binary[pos:pos+chunk['byteLength']]
        assert png[:8] == b'\x89PNG\r\n\x1a\n'
        map_sizes.append(struct.unpack('>II', png[16:24]))
        original = path.parent/'maps'/(image['name']+'.png')
        if original.exists():
            assert png==original.read_bytes(), 'wrong packed map'
    assert len(set(map_sizes)) == 1
    assert not any('uri' in b for b in data['buffers'])
    for shader in data['materials']:
        assert 'normalTexture' in shader
        pbr = shader['pbrMetallicRoughness']
        assert 'baseColorTexture' in pbr and 'metallicRoughnessTexture' in pbr
    for mesh in data['meshes']:
        for p in mesh['primitives']:
            assert {'POSITION', 'NORMAL', 'TEXCOORD_0', 'TANGENT'} <= p['attributes'].keys()
            assert 'material' in p
    return {
        'sha256': sha256(path.read_bytes()).hexdigest(),
        'bytes': declared, 'materials': len(data['materials']),
        'embedded_maps': len(data['images']), 'map_size': map_sizes[0],
        'primitives': sum(len(m['primitives']) for m in data['meshes']),
    }


def test_mesh(objects):
    low, high = [1e6] * 3, [-1e6] * 3
    vertices, triangles = [], []
    n_open, n_degenerate, n_flat = 0, 0, 0
    for obj in objects:
        geo = obj.data
        assert geo.uv_layers.active and geo.materials
        geo.calc_loop_triangles()
        start = len(vertices)
        vertices += [obj.matrix_world @ v.co for v in geo.vertices]
        for v in vertices[start:]:
            for d in range(3):
                low[d] = min(low[d], v[d])
                high[d] = max(high[d], v[d])
        uv = geo.uv_layers.active.data
        for tri in geo.loop_triangles:
            triangles.append(tuple(start + j for j in tri.vertices))
            if tri.area < 1e-13:
                n_degenerate += 1
            a, b, c = [uv[j].uv.copy() for j in tri.loops]
            if abs((b-a).cross(c-a)) < 1e-12:
                n_flat += 1
        # glTF stores split per-corner attributes as duplicated vertices.
        bm = bmesh.new()
        bm.from_mesh(geo)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0000005)
        n_open += sum(not e.is_manifold for e in bm.edges)
        bm.free()
    bvh = BVHTree.FromPolygons(vertices, triangles, all_triangles=True)
    return bvh, {
        'objects': len(objects), 'vertices': len(vertices),
        'triangles': len(triangles), 'open_edges_after_weld': n_open,
        'degenerate_triangles': n_degenerate, 'flat_uv': n_flat,
        'bounds': [[round(f, 6) for f in p] for p in (low, high)],
    }


def grip(tree):
    # Measure what a thumb, index finger and palm touch on the outside.
    table = []
    for z in (-.05, -.025, 0, .025, .05):
        sizes = []
        for direction in ((1,0,0), (-1,0,0), (0,1,0), (0,-1,0)):
            u = Vector(direction)
            center = Vector((0,0,z))
            _, _, index, distance = tree.ray_cast(center+.038*u, -u, .038)
            assert index is not None, 'gap in the grip'
            sizes.append(round((.038-distance) * 1000, 2))
            assert .010 < .038-distance < .0205
        table.append((int(round(z*1000)), *sizes))
    return table


def projection(mesh, target, azimuth, depression, field):
    a,b = math.radians(azimuth),math.radians(depression)
    forward=Vector((-math.sin(a)*math.cos(b), math.cos(a)*math.cos(b),-math.sin(b)))
    right=Vector((math.cos(a),math.sin(a),0))
    up=right.cross(forward).normalized()
    origin=Vector(target)-2*forward
    step=field/1080/4
    radius=math.ceil(.57/step)
    mask=set()
    for i in range(-radius,radius):
        x=origin+(i+.5)*step*right
        for j in range(-radius,radius):
            hit=mesh.ray_cast(x+(j+.5)*step*up,forward,4)
            if hit[2] is not None:
                mask.add((i,j))
    assert mask
    return mask


def compare(name, a,b):
    results=[]
    center=(0,0,.33) if name=='E02' else (0,-.076,-.090)
    for field,angle in [(16,49),(32,54)]:
        for view in (0,45,90,135,180,225,270,315):
            x=projection(a,center,view,angle,field)
            y=projection(b,center,view,angle,field)
            err=len(x^y)/16
            results.append(dict(field=field,angle=angle,azimuth=view,
                                area_px=len(x)/16,delta_px=err,
                                iou=round(len(x&y)/len(x|y),5)))
    print('PROJECTION',name,'max changed area',max(results,key=lambda r:r['delta_px']),
          'min IoU',min(results,key=lambda r:r['iou']))
    return results


def verify(path):
    data = verify_glb_binary(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False)
    bpy.context.view_layer.update()
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bvh, stats = test_mesh(objects)
    data.update(stats)
    data['grip_mm_z_xp_xn_yp_yn'] = grip(bvh)
    if path.stem.startswith('E11'):
        # The y=-30 mm plane lies beyond the entire grip. Sample the space
        # left for the outer knuckles over a 100 × 100 mm patch.
        gaps=[]
        for x in range(-50,51,2):
            for z in range(-50,51,2):
                p=Vector((x*.001,-.030,z*.001))
                hit,_,idx,dist=bvh.ray_cast(p,Vector((0,-1,0)),.15)
                assert idx is not None and hit.y<-.062
                gaps.append(-hit.y)
        data['axis_to_backboard_min_mm']=round(min(gaps)*1000,2)
    print('GEAR_IMPORT', path.stem, json.dumps(data, ensure_ascii=False))
    assert stats['degenerate_triangles'] == stats['open_edges_after_weld'] == stats['flat_uv'] == 0
    assert data['objects']==data['primitives']==1
    expected=([-.09,-.02,-.14775],[.09,.02,.808]) if path.stem.startswith('E02') else (
            [-.241,-.153,-.435],[.241,.016,.255])
    assert max(abs(x-y) for a,b in zip(stats['bounds'],expected) for x,y in zip(a,b))<.003
    return data,bvh


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    root = Path(args[0])
    if '--challenge' in args:
        args.remove('--challenge')
        try:
            grip(BVHTree.FromPolygons([(5,0,0),(6,0,0),(5,1,1)],[(0,1,2)],all_triangles=True))
        except AssertionError as exc:
            assert str(exc)=='gap in the grip'
            print('CHALLENGE missing grip rejected')
        else:
            raise AssertionError('missing grip went undetected')
    pairs = {k: verify(root / (k+'.glb')) for k in (args[2:] or ['E02','E11','E02_lod','E11_lod'])}
    results = {k:p[0] for k,p in pairs.items()}
    for key in ('E02','E11'):
        if key in pairs and key+'_lod' in pairs:
            results[key+'_lod']['views']=compare(key,pairs[key][1],pairs[key+'_lod'][1])
    if len(args) > 1:
        Path(args[1]).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
