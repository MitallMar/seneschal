"""Independent check of placement order and preserved transformations in the final GLB.
Also check the physical seam closure on the weathered pair of slabs."""
from stone import *
root=R/'Kit'
records=json.loads((root/'Placement.json').read_text())
raw=np.load(W/'build/ready.npz')
pieces=np.load(root/'Blocks.npz')
b=(R/'Models/Redoubt.glb').read_bytes()
d=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
counts={};seen=set();diff=0.;tri=0;total=0
basis=np.array([[1.,0,0],[0,0,1],[0,-1,0]])
for node in d['nodes']:
    mesh=d['meshes'][node['mesh']]
    total+=sum(d['accessors'][pr['indices']]['count']//3 for pr in mesh['primitives'])
    if ' · Q' not in node['name']:continue
    group,key,index=node['name'].split(' · ')
    j=int(index)
    entry=records[j]
    assert group==entry['group'][:2] and key==entry['key'] and j not in seen
    seen.add(j)
    matrix=Rotation.from_quat(node.get('rotation',(0,0,0,1))).as_matrix()@np.diag(node.get('scale',(1,1,1)))
    model=basis.T@matrix@basis
    delta=np.max(abs(model-np.array(entry['linear'])))
    err=np.max(abs(basis.T@node['translation']-entry['xyz']))
    assert max(delta,err)<.00001
    diff=max(diff,delta,err)
    cnt=len(pieces[key+'f'])
    assert cnt==d['accessors'][mesh['primitives'][0]['indices']]['count']//3
    tri+=cnt
    counts[key]=counts.get(key,0)+1
assert len(seen)==len(records)==2621
assert len(counts)==24
for i,(g,k) in enumerate(raw['keys']):
    if g.startswith('01') and k in ('band','voussoir'):
        f=raw['f'+str(i)]
        es=np.sort(np.stack([f,np.roll(f,1,axis=1)],2).reshape(-1,2),1)
        assert np.all(np.unique(es,axis=0,return_counts=True)[1]==2)
report=dict(placed=len(records),models=len(counts),kits=counts,faces=len(set((r['key'],r['quarter']) for r in records)),max_error=diff,
            triangles=total,instanced=tri,percentage=round(tri/total*100,2))
print(report)
(W/'qa'/'placement-proof.json').write_text(json.dumps(report,indent=2))
