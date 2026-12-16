exec(open('scene.py',encoding='utf8').read())
ref=np.load('check/ref.npz')
assert np.array_equal(V,ref['V']) and np.array_equal(T,ref['T'])
assert mesh.data.shape_keys.key_blocks['F6 | Rear'].value==1
letter=sys.argv[-1]
scales={'Chestnut':.67,'Pearl':.46,'Gold':.49,'Violet':.65,'Honey':.58}
def inspect(name,x,r):
    a=x.astype(float)*1000
    roots=[tree.find_nearest(Vector(p))[3] for p in a[:,0]]
    print(name,len(x),'root max',max(roots),'diameter',np.median(r[:,0]*2000),flush=True)
    assert max(roots)<.001
    low=[]
    for u in [.25,.5,.75,1.]:
        samples=(1-u)*a[:,:-1]+u*a[:,1:]
        gap=np.empty(samples.shape[:2])
        for i,row in enumerate(samples):
            for j,p in enumerate(row):
                q,n,_,d=tree.find_nearest(Vector(p))
                gap[i,j]=d if (Vector(p)-q).dot(n)>0 else -d
        skin=gap-((1-u)*r[:,:-1]+u*r[:,1:])*1000
        low.append([gap.min(),skin.min(),skin[:,1:].min(),(gap<-.01).sum()])
    print('min axis, surface, surface after first segment, negative samples',np.min(low,axis=0)[:3],sum(b[-1] for b in low),flush=True)
    assert min(b[0] for b in low)>-.01
total=0
fixed=0
record={}
for o in hair:
    a,r=read(o)
    name=o.name
    total+=len(a)
    assert np.isfinite(a).all() and (r>0).all()
    assert o.active_material.name==next((n for n in scales if name.endswith(n)),'Chestnut')
    if name in ref:
        x=ref[name]
        assert np.array_equal(x[:,[0,-1]],a[:,[0,-1]])
        assert np.array_equal(ref[name+'_r']*scales.get(name,1.),r)
        if name=='Pearl' and letter!='A':
            mask=np.linalg.norm(np.diff(x,axis=1),axis=2).sum(1)<.2
            assert np.array_equal(a[~mask],x[~mask])
            assert np.all(np.any(x[mask]!=a[mask],axis=(1,2)))
            record[name]=a
            if letter=='D':inspect(name,a[mask],r[mask])
        else:assert np.array_equal(a,x)
        if name.startswith('07 '):fixed+=len(a)
    else:
        record[name]=a
        record[name+'_r']=r
        if letter=='D':
            inspect(name,a,r)
            if name.endswith('Gold'):
                for sign in [-1,1]:
                    part=a[sign*a[:,0,0]>0]*1000
                    print('side',sign,len(part),'root median',np.median(part[:,0],0),'z min',part[:,:,2].min())
        else:print(name,len(a))
assert total==dict(A=79132,B=80336,C=81666,D=83010)[letter]
if letter=='D':np.savez('check/change.npz',**record)
else:
    with np.load('check/change.npz') as last:
        for name,val in record.items():assert np.array_equal(last[name],val)
print('OK',letter,'curves',total,'original 07 detail',fixed,'mesh',len(V),len(T),flush=True)
