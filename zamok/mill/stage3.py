"""Этап 3. Все режимы работают только в соседней копии v05."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from mill_site import s, path, out, camera, setup, render
from yard_export import export, audit

mode = sys.argv[-1]
assert path.name == 'Bedzin mill v05.blend' and out == path.parent/'Mill-v05'
assert not path.is_symlink() and not out.is_symlink()
source = path.with_name('Bedzin mill v04.blend')
reference = path.parent/'Mill-v04'/'bedzin_mill.json'
sha = lambda file: hashlib.sha256(file.read_bytes()).hexdigest()
assert sha(source) == 'f39f378f39931666ed63a689b4414380be1ac8fc8d50d4075ff45a5ab715efcf'
assert sha(reference) == 'd9078153f2ea6fd1f176bf6c2b97a109d4c2f7a66168d68af30aba051d0ab57b'
if mode == 'baseline':
    backup = Path(str(path)+'1')
    assert sha(backup) == sha(source)
    bpy.ops.wm.open_mainfile(filepath=str(backup), use_scripts=False)
    s = bpy.context.scene
    import yard_export
    yard_export.s = s
    mode = 'before'
elif mode in ('before', 'prepare', 'original'):
    assert not path.samefile(source) and sha(path) == sha(source)
gate = ('entry', 'entry.north', 'entry.south')
s.frame_set(1)
graph = bpy.context.evaluated_depsgraph_get()


from gate_uv import read, mesh_report, unwrap


def inspect():
    record, objects = export()
    audit(record, objects)
    expected = json.loads(reference.read_text('utf8'))
    assert record == expected, [k for k in record if record[k] != expected[k]]
    (out/'bedzin_mill.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n','utf8')
    results = {}
    samples = {}
    for key, o in sorted(objects.items()):
        if o.type != 'MESH' or o['pcg_kind'] not in ('module', 'part'):
            continue
        ev = o.evaluated_get(graph)
        if key not in gate and o.modifiers:
            for layer in ev.data.uv_layers:
                samples[key+'/'+layer.name] = read(layer.uv, 'vector', 2)
        mat = np.array(ev.matrix_world)
        linear = mat[:3, :3]
        assert np.allclose(linear.T @ linear, np.eye(3), atol=1e-4) and np.linalg.det(linear) > 0
        results[key] = dict(matrix=mat.tolist(), parent=o.parent.get('pcg_id') if o.parent else None,
                            modifiers=[mod.type for mod in o.modifiers],
                            base=mesh_report(o), evaluated=mesh_report(ev))
    assert len(results) == 69
    print('UNITS', s.unit_settings.system, s.unit_settings.scale_length)
    for stage in ('base', 'evaluated'):
        rows = [v[stage] for v in results.values()]
        print(stage, {k:sum(r[k] for r in rows) for k in rows[0] if isinstance(rows[0][k], int)})
        print('NO UV', [k for k,v in results.items() if not v[stage]['uv']])
        print('UV', sum(u['collapsed'] for r in rows for u in r['uv'].values()))
    (out/(mode+'.json')).write_text(json.dumps(results, ensure_ascii=False, indent=2),'utf8')
    np.savez(out/(mode+".npz"),**samples)
    return results


def shots(prefix):
    setup()
    s.cycles.max_bounces = 4
    s.view_settings.exposure = .33
    for group in s.collection.children:
        if not group.name.startswith(('M01','M03')):
            group.hide_render = True
    for name in ('valley_land','valley_roads','valley_brook'):
        s.collection.objects.link(s.objects[name])
    camera('M01.gate', (-26.5, 13.6, 5.2), (-18.8, 15.95, 3.55), 36)
    render('gate', prefix, 1440, 900, 20)
    render('layout', prefix, 1280, 850, 10)


if mode in ('before', 'after'):
    results = inspect()
elif mode in ('original','prepared'):
    shots(mode+'-')


def sweep():
    obs = {o['pcg_id']:o for o in s.objects if o.get('pcg_id') in (*gate,'entry_north','entry_south')}
    root, north, south = (obs[k] for k in gate)
    home = {k:o.matrix_world.copy() for k,o in obs.items()}
    for o, sign in ((north,1),(south,-1)):
        assert o.parent == root and o['motion'] == 'hinge_z' and not o.constraints
        relative = root.matrix_world.inverted() @ o.matrix_world
        assert math.dist(relative.translation, (0,sign*2.337,.19)) < .0002
        assert abs(math.degrees(relative.to_euler().z)+sign*8) < .001
        assert abs(min(v.co.x for v in o.data.vertices)) < .0001
        z = o.rotation_euler.z
        o.rotation_euler.z += math.radians(-sign*82)
        bpy.context.view_layer.update()
        assert all(obj.matrix_world == home[k] for k,obj in obs.items() if obj != o)
        assert math.dist(o.matrix_world.translation, home[o['pcg_id']].translation) < .0001
        o.rotation_euler.z = z
        bpy.context.view_layer.update()
    assert north.data != south.data
    # В локальной системе стоек. Каждый угол задан от направления проезда.
    from mathutils import Matrix
    def shape(key, angle=0):
        m = obs[key].evaluated_get(graph).data
        transform = home['entry'].inverted() @ home[key] @ Matrix.Rotation(math.radians(angle),4,'Z')
        points = [transform @ v.co for v in m.vertices]
        return BVHTree.FromPolygons(points, [p.vertices[:] for p in m.polygons]), points
    fixed = {k:shape(k)[0] for k in ('entry','entry_north','entry_south')}
    posts = shape('entry')[1]
    print('POSTS', 2*min(abs(p.y) for p in posts if p.z < 2), 2*min(abs(p.y) for p in posts))
    hits = {}
    for angle in range(8,91):
        left, lp = shape('entry.north',8-angle)
        right, rp = shape('entry.south',angle-8)
        if angle in (8,90):
            print('GAP',angle,min(p.y for p in lp)-max(p.y for p in rp))
        pairs = [('leaves', left,right)]
        for label,leaf in [('north',left),('south',right)]:
            pairs.extend((label+'/'+k,leaf,tree) for k,tree in fixed.items())
        for label,a,b in pairs:
            if a.overlap(b):
                hits.setdefault(label,[]).append(angle)
    print('CONTACT',hits)


if mode == 'test' or mode in ('before','after'):
    sweep()


def compare(results):
    old = json.loads((out/'before.json').read_text('utf8'))
    for key,now in results.items():
        prev = old[key]
        if key not in gate:
            if now != prev:
                a = now['evaluated'].copy()
                b = prev['evaluated'].copy()
                uv, ref = a.pop('uv'), b.pop('uv')
                assert a == b and uv.keys() == ref.keys() and now['modifiers']
                assert dict(now,evaluated=None) == dict(prev,evaluated=None)
                for name in uv:
                    index = key+'/'+name
                    with np.load(out/'before.npz') as first, np.load(out/'after.npz') as second:
                        delta = np.abs(first[index]-second[index])
                    print('UV_DELTA',index,float(delta.max()),int((delta>0).sum()))
                    assert delta.max() <= 1e-5, index
            continue
        assert now['matrix'] == prev['matrix'] and now['parent'] == prev['parent']
        assert prev['modifiers'] == ['BEVEL'] and not now['modifiers']
        for stage in ('base','evaluated'):
            fields = now[stage].copy()
            uv = fields.pop('uv')['GateUV']
            print(key,stage,uv)
            assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
            target = prev['evaluated'].copy()
            assert not target.pop('uv')
            assert fields == target, (key,[k for k in fields if fields[k]!=target[k]])


if mode == 'prepare':
    # Не сохранять видимость разметки и настройки рендера из измерительного прохода.
    for key in gate:
        o = next(o for o in s.objects if o.get('pcg_id') == key)
        assert not o.data.uv_layers and o.data.users == 1
        ev = o.evaluated_get(graph)
        mesh = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=graph)
        o.modifiers.clear()
        o.data = mesh
        unwrap(mesh)
        bpy.context.view_layer.update()
    current = json.loads((out/'before.json').read_text('utf8'))
    for key in gate:
        o = next(o for o in s.objects if o.get('pcg_id') == key)
        current[key].update(modifiers=[],base=mesh_report(o), evaluated=mesh_report(o.evaluated_get(graph)))
    compare(current)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path), relative_remap=False) == {'FINISHED'}
elif mode == 'after':
    compare(results)
