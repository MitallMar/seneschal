"""One immutable projection of DI and native workshops into a common coordinate and material model."""
from .register import *
from ..tooling import select
import uuid,ast,time
from collections import Counter

def sha_text(s):
    return hashlib.sha256(s.encode('utf8')).hexdigest()

def link_originals(lib):
    # The original hardware is instanced by Outfit01/cut.py. Check the actual triangles
    # before replacing the baked shape with a pose of the master, for both mesh levels.
    base=lib.items['pass-hardware@1']
    linked=[]
    for ref,item in lib.items.items():
        if item['code'] not in ('E16','E39','EQ17','Harness'):continue
        for level,parts in item['levels'].items():
            for row in parts:
                match=re.search(r'(Pass badge|Brow mark|[Bb]uckle)_(\w+)\.',row['name'])
                if not match:continue
                orig=next(r for r in base['levels'][level] if r['name'].endswith('_'+match[2]))
                a,f=parse_piece(lib.pool,orig,True)
                b,t=parse_piece(lib.pool,row,True)
                require(a.shape==b.shape and np.array_equal(f,t),'hardware topology')
                x=a-a.mean(0);y=b-b.mean(0)
                u,z,vt=np.linalg.svd(x.T@y)
                matrix=(u@vt)*(z.sum()/(x*x).sum())
                error=float(np.max(np.linalg.norm(x@matrix-y,axis=1)))
                require(error<.01 and np.linalg.det(matrix)>0,'hardware fit '+ref)
                linked.append(error)
                row.update(geo=orig['geo'],basis=matrix.T.round(10).tolist(),
                    at=(np.array(row['at'])+b.mean(0)-a.mean(0)@matrix).round(6).tolist(),
                    shared='pass-buckle@1' if 'uckle' in match[1] else 'pass-mark@1')
    lib.book['linked']=dict(count=len(linked),max_error_mm=round(max(linked),6))
    live={r['geo'] for x in lib.items.values() for series in x['levels'].values() for r in series}
    live.update(r['geo'] for group in lib.book['shieldParts'].values() for r in group)
    lib.pool={k:v for k,v in lib.pool.items() if k in live}
    for ref in lib.book['native']['tools'].values():
        for rows in lib.items[ref['ref']]['levels'].values():
            for row in rows:
                if row['name']=='Hide_grip':row['shared']='tool-grip@1'
    lib.group('tool-grip@1','DI-0097@v02',lambda r:r['name']=='Hide_grip','Кожаная часть рукояти')

def compile_stock(dest,extend=False):
    donor_tool=select('dt')
    fresh(dest)
    work=fresh(WORK/('input-'+uuid.uuid4().hex[:12]))
    lib=Library(work)
    save(work/'tool.json',donor_tool.passport())
    lib.founders()
    lib.blender()
    lib.outfit()
    standard(lib)
    kit(lib,donor_tool)
    w04(lib)
    fitted(lib,donor_tool)
    link_originals(lib)
    for k,item in lib.items.items():
        for level,rows in item['levels'].items():
            require(rows and len(rows)==len({p['name'] for p in rows}),'bad layers '+k)
        if item['main'] and k.startswith('DI-'):
            require(k.split('@')[1]==lib.di[k.split('@')[0]]['current'],'changed current')
    for key in lib.di:
        require(key+'@'+lib.di[key]['current'] in lib.items,'no current geometry for '+key)
    # Index a single copy of each placement of a native object. Logical details are shared across sets.
    bycode=collections.defaultdict(list)
    for k,v in lib.items.items():
        bycode[v['code']].append(k)
    lib.book['byCode']=bycode
    lib.book['alias']={k:id+'@'+r['current'] for id,r in lib.di.items() for k in [id,*r['aliases']]}
    for k,v in lib.book['native']['tools'].items():lib.book['alias'][k]=v['ref']
    for code,refs in bycode.items():
        main=[k for k in refs if lib.items[k]['main']]
        if len(main)==1:lib.book['alias'].setdefault(code,main[0])
    for k,rec in lib.di.items():
        for rev,entry in rec['versions'].items():
            # Expose the related appearance, icons, source and fitting files with their native version.
            entry['files']={k:v for k,v in entry['files'].items() if k in ('glb','lod','special','special_lod','icon','icon128','icon256','view','master','recipe','sculta','sculta_lod','dark','proof','design','raw','raw_lod','equipped')}
    for k,entry in lib.book['ids'].items():
        if k=='omut@1':entry['ref']='E35@kit04/omut'
    lib.book['native']['gearVariants']={'nevod.ford':'EQ49@workshop02','assembly03':'EQ48@kit04/pleten'}
    lib.book['aliases03']={'twin':'arm-twin@1','grip':'arm-grip@1'}
    lib.book['paintSources']=PALETTE['from']
    for mat in MATS:lib.by_id['material/'+mat]=dict(type='material',label=MATS[mat][0])
    rows=[r for item in lib.items.values() for series in item['levels'].values() for r in series]
    allrows=rows+[p for group in lib.book['shieldParts'].values() for p in group]
    scope=collections.defaultdict(set)
    for k,item in lib.items.items():
        for row in item['levels']['detail']:scope[row['geo']].add(item['kind'])
    stats=dict(di=len(lib.di),revisions=sum(len(v['versions']) for v in lib.di.values()),
               variants=len(lib.items),materials=len(MATS),details=sum(len(i['levels']['detail']) for i in lib.items.values()),
               placements=len(rows),geometries=len(lib.pool),programs=len(lib.programs),inputs=len(lib.hashes),
               ids=len(lib.by_id)-len(MATS),shared_shapes=sum(len(g)>1 for g in scope.values()))
    require(set(lib.pool)=={r['geo'] for r in allrows},'orphan mesh')
    lib.book['stats']=stats
    from .cards import number
    number(lib.book,extend)
    lib.book['revision']=digest(lib.book)
    js(dest/'stock.js','equipmentStock',lib.book)
    js(dest/'shapes.js','equipmentShapes',lib.pool)
    (dest/'sources.json').write_text(compact(lib.programs),'utf8')
    save(work/'inputs.json',lib.hashes)
    return dict(stats,work=work.name,revision=lib.book['revision'][:12])

def resolve(db,address,profile=None):
    if address in db.get('cards',{}):address=db['cards'][address]['ref']
    ref=db['alias'].get(address,address)
    names=None
    group=None
    if ref in db['items']:return ref,db['items'][ref]['levels']
    if '#' in ref:
        owner,key=ref.split('#',1)
        owner,parts=resolve(db,owner,profile)
        levels={l:[row for row in pieces if row['name']==key] for l,pieces in parts.items()}
        require(any(levels.values()),'no node '+key)
        return owner,levels
    if ref in db['ids'] and db['ids'][ref].get('ref'):return resolve(db,db['ids'][ref]['ref'])
    require(ref in db['groups'],'unknown geometry '+address)
    spec=db['groups'][ref]
    if 'ref' in spec:
        key=spec['ref']
        return key,{l:[r for r in rows if r['name'] in spec['levels'].get(l,[])] for l,rows in db['items'][key]['levels'].items()}
    if 'parents' in spec:
        parent=next((k for k in spec['parents'] if not profile or profile in db['groups'][k]['variants']),None)
        require(parent,'no such profile for '+ref)
        names=spec['parents'][parent]
        spec=db['groups'][parent]
    presets=spec['variants']
    profile=profile or ('pleten' if 'pleten' in presets else next(iter(presets)))
    require(profile in presets,'incompatible shield profile')
    result={}
    for level,h in presets[profile].items():
        result[level]=[r for r in db['shieldParts'][h] if names is None or r['name'] in names[h]]
    return profile,result

def check_data(dest,inputs=False):
    db=payload(dest/'stock.js','equipmentStock')
    revision=db.pop('revision')
    require(digest(db)==revision,'registry changed')
    pool=payload(dest/'shapes.js','equipmentShapes')
    programs=read(dest/'sources.json')
    for key,p in pool.items():
        binary=dec(p)
        require(hashlib.sha256(binary).hexdigest()==key,'damaged shape '+key)
        unpack(binary)
    for key,expr in programs.items():require(sha_text(expr)==key,'damaged program')
    count=0
    for series in [*[rows for item in db['items'].values() for rows in item['levels'].values()],*db['shieldParts'].values()]:
        for row in series:
            require(row['geo'] in pool and row['mat'] in db['materials'] and ('expr' not in row or row['expr'] in programs),'unresolved part')
            count+=1
    for id,card in db['cards'].items():
        _,levels=resolve(db,id)
        require(card['available']==[l for l in LEVELS if levels[l]] and card['tags'] and card['desc'],'bad card '+id)
    for key,meta in db['ids'].items():
        if meta['type']=='material':continue
        ref,group=resolve(db,key)
        require(any(group.values()),'empty selection '+key)
    if inputs:
        for k,h in db['inputs'].items():
            path=(ART/k).resolve(strict=True)
            require(path.is_relative_to(ART.resolve()) and sha(path)==h,'changed donor '+k)
        require(set(principal())==set(db['di']),'new DI assets, rebuild stock')
    return dict(revision=revision[:12],checked=count,geometry=len(pool),raw=len(programs))

if __name__=='__main__':
    dest=Path(sys.argv[1])
    print(compile_stock(dest),flush=True)
    print(check_data(dest,True))
