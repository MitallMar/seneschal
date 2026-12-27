"""Compile reusable sections, preserve Sculta instances, fit them to the shared datum."""
from modules import *
import numpy as np
import shutil
W03=HERE.parent/'workshop03'
sys.path.insert(0,str(W03))
from field import stations,Writer,normalized
sys.path.insert(0,str(HERE))
COLORS={
 'Oak':'694334','OakA':'9d6943','OakB':'835336','OakC':'af7648','Hide':'713b2b',
 'Lacquer':'963e30','Wrap':'a86642','Iron':'3d4449','Steel':'708596','Brass':'d8a053',
 'Linen':'d8a364','Bone':'d7b583','Char':'bb7842','Edge':'e7b269','Hone':'b6c8ce',
 'Bark':'54362b','Fold':'98613e','Cut':'bc8956','Saddle':'723e2e','Soot':'302527',
 'Cord':'c59865','Stud':'cc9958','Bronze':'98683e','Forge':'3c4041','Madder':'823729','Suede':'a27851'}
METAL={'Iron','Steel','Brass','Bronze','Forge','Stud','Hone'}
CODE=[HERE/x for x in ('shared.py','modules.py','straps.py','build.py')]+[
 W02/'stock.py',W02/'wicker.py',W02/'base02.py',SH/'forms.py',SH/'bridge.py',E/'glb.py',
 E/'primitives.py',E/'common.py',W03/'field.py',W03/'roots.py']
LEVELS=('detail','lod')
def tint(name):
    if name.startswith('Oak_stave'):return 'Oak'+'ABC'[int(name[9:])%3]
    if name=='Edge_lozenge':return 'Hone'
    return name.split('_')[0]
def material(w,key):
    rgb=[(int(COLORS[key][i:i+2],16)/255)**2.2 for i in [0,2,4]]
    w.j['materials'].append(dict(name=key,pbrMetallicRoughness=dict(baseColorFactor=rgb+[1],
        roughnessFactor=.48 if key in METAL else .84,metallicFactor=.62 if key in METAL else 0)))
    return len(w.j['materials'])-1
def scene(path,parts):
    w=Writer()
    mats={}
    for slot,by_color in parts.items():
        prims=[]
        for color,(v,n,f) in by_color.items():
            if color not in mats:mats[color]=material(w,color)
            prims.append(w.primitive(v,f,n,mats[color]))
        w.mesh(slot,prims)
    w.write(path)

def compiled(g,bow,low):
    groups={};record={};world=g.pose()[0]
    for i,node in enumerate(g.nodes):
        name=node['name']
        v,f=g.mesh(node['mesh'])
        tr=world[i]
        v=v@tr[:3,:3].T+tr[:3,3]
        if np.linalg.det(tr[:3,:3])<0:f=f[:,::-1]
        expect=np.array(node['extras']['sculta']['size'])*1000
        require(np.max(abs(np.ptp(v,axis=0)-expect))<.035,'instance size '+name)
        if bow:
            if np.ptp(v[:,0])>27:v,f=stations(v,f,44 if low else 27)
            v[:,1]+=bow*v[:,0]**2
        tri=v[f]
        norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        require(np.min(np.linalg.norm(norm,axis=1))>1.e-7,'sliver '+name)
        color=tint(name)
        record[name]=dict(material=color,bounds_mm=np.round([v.min(0),v.max(0)],3).tolist(),faces=len(f))
        groups.setdefault(color,[]).append((tri.reshape(-1,3),np.repeat(normalized(norm),3,axis=0)))
    result={}
    for key,pieces in groups.items():
        a=np.vstack([p[0] for p in pieces]);b=np.vstack([p[1] for p in pieces])
        result[key]=(a,b,np.arange(len(a)).reshape(-1,3))
    return result,record

def reload(g):
    out={}
    for mesh in g.j['meshes']:
        group=out[mesh['name']]={}
        for p in mesh['primitives']:
            a=p['attributes']
            v=g.arr(a['POSITION'])@YUP.T*1000
            n=g.arr(a['NORMAL'])@YUP.T
            f=g.arr(p['indices']).reshape(-1,3)
            group[g.j['materials'][p['material']]['name']]=(v,n,f)
    return out

def group(store,card,slot,level,form,shape):
    low=level=='lod'
    arm=slot=='hold' and shape['shape']=='long'
    bow=0. if slot=='hold' else shape['curve']
    key=card[slot]
    if arm:
        path=support_path(card,low)
        sig=sha(path)
        require(sig==read(HERE/'donors.json')[path.relative_to(BASE).as_posix()],'unverified donor')
    else:sig=digest(form[slot])
    def create(d):
        parts=supports(card,low,d/'kit') if arm else form[slot]
        g=bake(d,{slot:parts})
        data,info=compiled(g,bow,low)
        scene(d/'part.glb',{slot:data})
        rec=dict(id=key,slot=slot,level=level,anchors=LIB['axes'],adapt=PARTS[key][3],source=PARTS[key][2],
                 bow_per_mm=bow,origin_sha=sig if arm else None,nodes=info)
        save(d/'part.json',rec)
        return dict(id=key,slot=slot,nodes=len(info),faces=sum(x['faces'] for x in info.values()))
    args=dict(id=key,slot=slot,metadata=PARTS[key],axes=LIB['axes'],form=sig,level=level,bow=bow,numpy=np.__version__)
    return store.run('part',key+' '+level,args,CODE,create,[SCULTA])

def prepare(store,card,slots=SLOTS):
    shape=describe(card)
    result={}
    for level in LEVELS:
        forms=patterns(card,level=='lod')
        for s in slots:result[level,s]=group(store,card,s,level,forms,shape)
    return result

def combine(dest,card,parts):
    shape=describe(card)
    save(dest/'card.json',card)
    groups={}
    for level in LEVELS:
        out=fresh(dest/level)
        pieces={};text=[];groups[level]={}
        for s in SLOTS:
            part=parts[level,s]
            pieces.update(reload(Glb(part.at('part.glb'))))
            groups[level][s]=dict(part.result,sha=part.hashes['part.glb'],key=part.key)
            if (part.path/'kit').exists():shutil.copytree(part.path/'kit',out/'kit')
            text.append('# '+s+' '+card[s]+'\n'+'\n'.join(part.at('parts.sculta').read_text('utf8').splitlines()[1:]))
            shutil.copyfile(part.at('part.json'),out/(s+'.json'))
        scene(out/'shield.glb',pieces)
        (out/'shield.sculta').write_text('units("m")\n'+'\n'.join(text)+'\n','utf8',newline='\n')
        # Re-evaluate the combined program independently of the cached modules.
        p=subprocess.run([SCULTA,'eval','--strict','--scene','--fs-root',str(out.resolve()),'--out','raw.glb',
                          'shield.sculta'],cwd=out,capture_output=True,timeout=140,creationflags=HIDDEN)
        require(not p.returncode,(p.stdout+p.stderr).decode('utf8',errors='replace')[:350])
        g=Glb(out/'raw.glb')
        require(len(g.nodes)==sum(q['nodes'] for q in groups[level].values()),'lost combined nodes')
        require(set(g.names)=={n for slot in SLOTS for n in read(out/(slot+'.json'))['nodes']},'unexpected labels')
    save(dest/'parts.json',dict(groups=groups,shape=shape,datum=LIB['axes']))
    return dict(shape=shape,groups=groups)

def assemble(store,card,parts):
    args=dict(card=card,axes=LIB['axes'],parts=[parts[l,k].hashes for l in LEVELS for k in SLOTS])
    return store.run('assembly',card['name'],args,CODE,lambda d:combine(d,card,parts),[SCULTA])
