"""Reopen the delivered GLB on CPU, verify output nodes, dimensions, maps, finite triangles and moving lid."""
import bpy,math,sys,json,struct,time,hashlib
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
p=Path(sys.argv[-1])
d=p.parent
meta=json.loads((d/'build.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(p))
bpy.context.view_layer.update()
objects={o.name:o for o in s.objects if o.type=='MESH' and o.name!='Icosphere'}
assert objects.keys()==meta['nodes'].keys(),(list(objects),list(meta['nodes']))
for ob in objects.values():
    ob.data.calc_loop_triangles()
    assert len(ob.data.loop_triangles)==meta['nodes'][ob.name]['triangles']
    assert (ob.location-V(meta['nodes'][ob.name]['pivot'])).length<.000001
    assert len(ob.data.uv_layers)==1
with p.open('rb') as f:
    magic,rev,total,size,kind=struct.unpack('<4sIII4s',f.read(20));assert magic==b'glTF' and rev==2 and kind==b'JSON' and total==p.stat().st_size
    j=json.loads(f.read(size))
assert all('bufferView' in i for i in j['images'])
assert all('TANGENT' in prim['attributes'] for m in j['meshes'] for prim in m['primitives'])
assert not j.get('animations')
triangles=sum(j['accessors'][prim['indices']]['count']//3 for m in j['meshes'] for prim in m['primitives'])
assert triangles==meta['triangles']
positions=[o.matrix_world@v.co for o in objects.values() for v in o.data.vertices]
bounds=[[min(v[i] for v in positions),max(v[i] for v in positions)] for i in range(3)]
assert all(abs(a-b)<.00001 for row,expected in zip(bounds,meta['bounds']) for a,b in zip(row,expected))
assert abs(bounds[2][0])<.001
result=dict(blender=bpy.app.version_string,nodes=list(objects),maps=len(j['images']),triangles=triangles,bounds=bounds,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def tree(o):
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    f=[t.vertices[:] for t in o.data.loop_triangles]
    return BVHTree.FromPolygons(pts,f,all_triangles=True),pts,f
if p.stem=='C02':
    blanket=tree(objects['C02_Cover'])[0]
    hits={k:len(blanket.overlap(tree(o)[0])) for k,o in objects.items() if k in ('C02_Deck','C02_Repair','C02_Frame')}
    result['cover_wood_contacts']=hits
    print('COVER',hits)
if p.stem=='C04':
    line=objects['C04_Line']
    target=line.data.shape_keys.key_blocks['Slack']
    attrs=j['meshes'][next(n['mesh'] for n in j['nodes'] if n['name']=='C04_Line')]
    assert attrs['extras']['targetNames']==['Slack']
    assert all(len(q['targets'])==1 for q in attrs['primitives'])
    def test(value):
        target.value=value
        bpy.context.view_layer.update()
        mesh=line.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        points=[v.co.copy() for v in mesh.vertices]
        return dict(value=value,low=min(p.z for p in points),end_min=min(p.z for p in points if abs(p.x)>1.07),end_max=max(p.z for p in points if abs(p.x)>1.07))
    result['droop']=[test(v) for v in [0,.5,1,0]]
    assert result['droop'][0]==result['droop'][-1]
    assert abs(result['droop'][0]['low']-result['droop'][2]['low']-.614)<.001
    assert len(set(m['end_min'] for m in result['droop']))==1
    print('SLACK',result['droop'])
if p.stem=='C01':
    lid=objects['C01_Lid'];lid.rotation_mode='XYZ'
    fixed={name:tree(o) for name,o in objects.items() if name not in ('C01_Lid','C01_Lock')}
    samples=[]
    for degree in range(0,105,2):
        lid.rotation_euler.x=-math.radians(degree)
        bpy.context.view_layer.update()
        moving,pts,faces=tree(lid)
        row={'degrees':degree,'highest':max(q.z for q in pts),'back':max(q.y for q in pts),'front':min(q.y for q in pts)}
        for name,(other,vs,fs) in fixed.items():
            overlap=moving.overlap(other)
            # Ignore only hinge contact at y=.296 z=.575 and the stationary pin.
            extra=[]
            for ia,ib in overlap:
                if name=='C01_Base' and any(all(abs(abs(q.x)-.351)<.059 and abs(q.y-.296)<.039 and abs(q.z-.575)<.047 for q in tri) for tri in ([pts[k] for k in faces[ia]],[vs[k] for k in fs[ib]])):continue
                extra.append((ia,ib))
            row[name]=len(extra)
            if extra and len(samples)<3:
                ia,ib=extra[0];print('EXTRA',degree,name,[tuple(round(v,3) for v in pts[k]) for k in faces[ia]],[tuple(round(v,3) for v in vs[k]) for k in fs[ib]])
        samples.append(row)
    result['sample_count']=len(samples)
    result['peak']=max(r['highest'] for r in samples)
    result['back']=max(r['back'] for r in samples)
    result['front']=min(r['front'] for r in samples)
    result['outside_hinges']=sum(r[n] for n in fixed for r in samples)
    result['contacts']=[(r['degrees'],[r[n] for n in fixed]) for r in samples if any(r[n] for n in fixed)]
    print('LID',result['outside_hinges'],result['contacts'][:10])
with (d/'glb_check.json').open('x') as out:json.dump(result,out,indent=2)
print('RESULT',result['triangles'],result['nodes'],result['maps'])
