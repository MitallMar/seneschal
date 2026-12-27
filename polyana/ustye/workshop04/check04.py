"""Check web exports against an independent CLI build; mutation and compatibility controls."""
import sys,zipfile,uuid
from shelf import *
def verify_web(d,build_dir):
    for level,suffix in zip(LEVELS,['','_lod']):
        src=Glb(build_dir/level/'shield.glb')
        web=Glb(d/('cross'+suffix+'.glb'))
        ids={n['name']:n['extras']['library_id'] for n in web.nodes if 'extras' in n}
        card=read(d/'cross.json')
        require(ids=={s:card[s] for s in SLOTS},'web slot names')
        require(not any(set(n)&{'matrix','translation','rotation','scale'} for n in web.nodes),'presentation transforms in export')
        def triangles(g):
            pieces=[]
            for m in g.j['meshes']:
                for p in m['primitives']:
                    mat=g.j['materials'][p['material']]
                    idx=g.arr(p['indices']).ravel()
                    xyz=g.arr(p['attributes']['POSITION'])[idx]
                    pieces.append((mat['name'],xyz,mat['pbrMetallicRoughness']['baseColorFactor']))
            return pieces
        a,b=triangles(src),triangles(web)
        require(len(a)==len(b) and all(t==u and np.allclose(x,y,rtol=0,atol=2.e-7) and np.allclose(c,f)
            for (t,x,c),(u,y,f) in zip(a,b)),'web geometry or palette drift')
    for key in ['kit','leaf']:
        with zipfile.ZipFile(d/(key+'.zip')) as z:
            require(z.testzip() is None and {'part.json','part.glb','parts.sculta'}<=set(z.namelist()),'kit archive')
def controls(root):
    for key,value in [('hold','watch-left@1'),('heart','staves@1'),('board','missing'),('size',[280,860]),('body','unknown')]:
        try:describe(dict(PRESETS['pleten'],**{key:value}))
        except ValueError:pass
        else:raise ValueError('accepted '+key)
    store=Store(WORK/'store')
    base=PRESETS['pleten']
    q=prepare(store,base)
    for k,v in [('heart','lozenge@1'),('face','staves@1'),('hold','arm-twin@1')]:
        p=prepare(store,dict(base,**{k:v}))
        require({s for l,s in q if q[l,s].key!=p[l,s].key}=={k},'unrelated invalidation')
    store.close({})
    sample=fresh(root/'negative')
    (sample/'single.txt').write_text('kept','utf8')
    seal(sample,{'job':'control'})
    (sample/'single.txt').write_text('altered','utf8')
    try:verify(sample)
    except ValueError as e:require('changed single.txt' in str(e),'unexpected verification failure')
    else:raise ValueError('accepted altered file')
if __name__=='__main__':
    d=Path(sys.argv[1]).absolute()
    out=d/'rebuilt'
    script=ROOT/'polyana/codex-skills/packages/equipment-workshop/scripts/workshop.py'
    subprocess.run([sys.executable,'-B',script,'shields','build',d/'cross.json',out],check=True)
    verify_web(d,out)
    controls(d)
    print('MATCH_OK 2 levels, 2 kits, 6 negative controls, 3 independent changes')
