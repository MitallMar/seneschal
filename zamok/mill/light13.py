"""Бендзин v13 · упрощение грунта. Работать в копии v12, каждый режим в новом процессе."""
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
# Служебные копии для v13. Исходные модули прежних версий остаются без изменений.
scene_file = Path(bpy.data.filepath)
assert scene_file.name == 'Bedzin mill v13.blend' and not scene_file.is_symlink()
work = scene_file.parent/'Mill-v13'
assert work.is_dir() and not work.is_symlink()
helpers = work/'checks13'
helpers.mkdir(exist_ok=True)
assert not helpers.is_symlink() and helpers.resolve().parent == work.resolve()
for name in ('mill_site','yard_export','gate_uv','gate06','shelter08'):
    text = Path(__file__).with_name(name+'.py').read_text('utf8')
    if name != 'gate_uv':
        last = 'v10' if name == 'gate06' else 'v11'
        token = f"'Bedzin mill {last}.blend')"
        assert text.count(token)==1
        text = text.replace(token, "'Bedzin mill v13.blend')")
    if name == 'mill_site':
        text = text.replace("out=path.parent/(", "out=path.parent/('Mill-v13' if path.stem.endswith('v13') else ")
    dest = helpers/(name+'.py')
    if dest.exists():
        assert dest.read_text('utf8') == text
    else:
        with dest.open('x',encoding='utf8') as f:
            f.write(text)
# Из v10 берём камеры, проверку посадки, профиля колеи и зазора до дороги.
earth = Path(__file__).with_name('earth10.py').read_text('utf8')
start = earth.index("source = path.with_name")
stop = earth.index("doc = json.loads")
earth = (earth[:start]+"mode = 'import'\nref = out/'bedzin_mill.json'\n"+earth[stop:])
earth = earth.replace("assert len(mesh.loops)==4*len(mesh.polygons)",
                      "assert len(mesh.loops)==3*len(mesh.polygons)")
dest = helpers/'terrain_checks.py'
if dest.exists():
    assert dest.read_text('utf8') == earth
else:
    with dest.open('x',encoding='utf8') as f:
        f.write(earth)
sys.path.insert(0, str(helpers))
from mill_site import s, path, out, setup, camera, render
from gate_uv import read, mesh_report
from yard_export import export, audit
import gate06
import shelter08

mode = sys.argv[-1]
source = path.with_name('Bedzin mill v12.blend')
ref = path.parent/'Mill-v12'/'bedzin_mill.json'
assert path.name == 'Bedzin mill v13.blend' and out == path.parent/'Mill-v13'
assert not path.is_symlink() and not out.is_symlink() and not path.samefile(source)
sha = gate06.sha
assert sha(source) == '341d91af5c2183c42a127d6ab00d158727defabb074a2e0d519fb31068901e20'
assert sha(ref) == sha(out/ref.name) == '18b2b8c2a0c3723da1773912ffffc6ff48ef06a3c56b32a67a255a87bfa2dc2f'
assert mode in ('before','try','check','save','verify','final')
if mode in ('before','try','check','save'):
    assert sha(path) == sha(source)

import terrain_checks as test
soil = test.soil
detail = s.objects['M10.Крошка и сухие травинки']
fields = ['edge_m','press','rut','tone','ridge']
assert not any(o.library or o.data.library or o.data.users!=1 or o.modifiers for o in (soil,detail))
assert soil.matrix_world==detail.matrix_world


def count():
    for ob in (soil,detail):
        m = ob.data
        m.calc_loop_triangles()
        ids = read(m.loop_triangles,'material_index',1,'i').ravel()
        print('COST',ob.name,len(m.vertices),len(m.polygons),len(ids),
              'materials',np.bincount(ids).tolist(),flush=True)


def samples():
    m = soil.data
    xyz = read(m.vertices,'co',3)
    values = np.column_stack([read(m.attributes[k].data,'value',1) for k in fields])
    return xyz,values


if mode=='before':
    count()
    xyz,values = samples()
    assert len(xyz)==348947
    np.savez(out/'original.npz',xyz=xyz,values=values,
             cells=read(soil.data.loops,'vertex_index',1,'i').reshape(-1,4))
    test.pictures('before')

def build():
    xyz,values = samples()
    ref_mesh = np.load(out/'original.npz',allow_pickle=False)
    assert np.array_equal(xyz,ref_mesh['xyz']) and np.array_equal(values,ref_mesh['values'])
    data = np.load(out/'thin.npz',allow_pickle=False)
    ids,faces = data['ids'],data['faces']
    assert len(np.unique(ids))==len(ids) and ids.min()>=0 and ids.max()<len(xyz)
    assert faces.shape[1]==3 and faces.max()<len(ids) and faces.min()>=0
    m = bpy.data.meshes.new('M13.Суглинок · двор и съезд')
    m.vertices.add(len(ids))
    m.vertices.foreach_set('co',xyz[ids].ravel())
    m.loops.add(faces.size)
    m.loops.foreach_set('vertex_index',faces.ravel())
    m.polygons.add(len(faces))
    m.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype='i'))
    m.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    m.update(calc_edges=True)
    for i,name in enumerate(fields):
        m.attributes.new(name,'FLOAT','POINT').data.foreach_set('value',values[ids,i])
    uv = m.uv_layers.new(name='YardUV')
    x,y = xyz[ids,:2].T
    uv.uv.foreach_set('vector',np.column_stack(((x+33)/51,(y-6)/25))[faces.ravel()].ravel())
    m.materials.append(soil.data.materials[0])
    soil.data = m
    bpy.context.view_layer.update()
    # Сохранить силуэт каждой оставшейся крошки и её исходный контакт с поверхностью.
    # Порядок v10: одна заглублённая точка, два кольца, затем трава по пять вершин.
    old = detail.data
    p = read(old.vertices,'co',3)
    idx = read(old.polygons,'material_index',1,'i').ravel()
    length = read(old.polygons,'loop_total',1,'i').ravel()
    start = read(old.polygons,'loop_start',1,'i').ravel()
    verts = read(old.loops,'vertex_index',1,'i').ravel()
    anchors = np.unique(verts[start[(idx<4)&(length==3)]])
    grass = int(verts[start[np.flatnonzero(idx>=4)[0]]])
    assert len(anchors)==6126 and len(p)-grass==8784*5
    new_z = test.heights(*p[anchors,:2].T,soil.name)
    # Для старых точек нужен исходный рельеф, без повторного вычисления шума.
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(xyz.tolist(),ref_mesh['cells'].tolist())
    old_z = np.array([tree.ray_cast((x,y,12),(0,0,-1))[0].z for x,y in p[anchors,:2]])
    dz = new_z-old_z
    assert np.max(abs(dz))<.01
    radius = (old_z-p[anchors,2])/.76
    sizes = np.diff(np.append(anchors,grass))
    assert np.isin(sizes,[9,11,13]).all()
    retain = radius>=.0075
    valid = np.r_[np.repeat(retain,sizes),np.ones(len(p)-grass,bool)]
    p[:grass,2] += np.repeat(dz,sizes)
    keep = valid[verts[start]]
    assert np.array_equal(np.repeat(keep,length),valid[verts])
    remap = np.cumsum(valid,dtype='i')-1
    corners = remap[verts[valid[verts]]]
    m = bpy.data.meshes.new('M13.Крошка и сухие травинки')
    m.vertices.add(int(valid.sum()))
    m.vertices.foreach_set('co',p[valid].ravel())
    m.loops.add(len(corners))
    m.loops.foreach_set('vertex_index',corners)
    m.polygons.add(int(keep.sum()))
    offsets = np.cumsum(length[keep],dtype='i')-length[keep]
    m.polygons.foreach_set('loop_start',offsets)
    m.update(calc_edges=True)
    for material in old.materials:
        m.materials.append(material)
    m.polygons.foreach_set('material_index',idx[keep])
    shading = np.empty(len(idx),bool)
    old.polygons.foreach_get('use_smooth',shading)
    m.polygons.foreach_set('use_smooth',shading[keep])
    m.update()
    detail.data = m
    bpy.context.view_layer.update()
    print('PEBBLES',retain.sum(),'adjusted mm',np.percentile(abs(dz[retain])*1000,[50,95,100]))
    count()


def heights_check():
    data = np.load(out/'original.npz',allow_pickle=False)
    xyz = data['xyz']
    edge,_,rut,_,ridge = data['values'].T
    # Сравнение по вертикали c одинаковыми XY вместо поиска ближайшей вершины.
    visible = edge<=.42
    p = xyz[visible]
    h = test.heights(*p[:,:2].T,soil.name)
    assert h.min()>-50
    delta = abs(h-p[:,2])*1000
    track = ((rut>.045)|(ridge>.055))[visible]
    for name,d in [('GROUND',delta),('TRACK',delta[track])]:
        print(name,'samples',len(d),'mm',np.percentile(d,[50,95,100]),flush=True)
    assert delta.max()<5.55 and delta[track].max()<2.25
    ids = np.load(out/'thin.npz',allow_pickle=False)['ids']
    pos,values = samples()
    assert np.array_equal(pos,xyz[ids]) and np.array_equal(values,data['values'][ids])
    uv = read(soil.data.uv_layers['YardUV'].uv,'vector',2)
    corners = read(soil.data.loops,'vertex_index',1,'i').ravel()
    expected = (pos[corners,:2]+[33,-6])/[51,25]
    assert np.max(abs(uv-expected))<2e-7


def validate():
    count()
    heights_check()
    visible = test.clearance()
    test.scatter_check(detail)
    test.supports()
    service = bpy.data.collections['M03 • PCGEx · разметка']
    layer = bpy.context.view_layer.layer_collection.children['M03 • Двор · схема'].children[service.name]
    visibility = service.hide_viewport,layer.hide_viewport
    record,items = export()
    service.hide_viewport,layer.hide_viewport = visibility
    gate06.update()
    assert record==test.doc
    audit(record,items)
    gate06.mode = 'gate-'+mode
    gate06.check()
    shelter08.validate('shelter-'+mode,ref)
    info = mesh_report(soil)
    info['visible'] = visible
    info['details'] = mesh_report(detail)
    for row in (info,info['details']):
        assert not any(row[k] for k in ('tiny','bad_normals','reversed_corners','multi',
                           'loose_vertices','loose_edges','winding','invalid_material')),row
    uv = info['uv']['YardUV']
    assert not any(uv[k] for k in ('negative','collapsed','outside','invalid'))
    assert info['triangles']+info['details']['triangles']<180000
    (out/(mode+'.json')).write_text(json.dumps(info,indent=2,ensure_ascii=False),'utf8')
    if mode=='verify':
        for prefix in ('','gate-','shelter-'):
            assert sha(out/(prefix+'save.json'))==sha(out/(prefix+'verify.json')),prefix
    print('LIGHT OK',mode,flush=True)


if mode in ('try','save','check'):
    initial = test.fixed()
    build()
    assert test.fixed()==initial
if mode in ('check','save','verify'):
    if mode=='verify':
        assert test.fixed()==json.loads((out/'fixed.json').read_text('utf8'))
    validate()
if mode=='save':
    assert test.fixed()==initial
    (out/'fixed.json').write_text(json.dumps(initial,indent=2),'utf8')
    s.render.filepath = '//Mill-v13/'
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False)=={'FINISHED'}
if mode=='try':
    heights_check()
    test.clearance()
if mode in ('try','final'):
    test.pictures(mode)
