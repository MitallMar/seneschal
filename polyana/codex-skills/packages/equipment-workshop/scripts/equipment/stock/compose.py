"""Assembly from one registry. Preserve a part's dimensions unless an explicit scale is supplied."""
from .registry import *
from scipy.spatial.transform import Rotation
from ..primitives import shift,spin
from ..pipeline import sculta
from ..tooling import select
from ..common import numeric
from math import ceil
import uuid
def vec(v):
    a=np.asarray(v,float)
    require(a.shape==(3,) and np.isfinite(a).all() and np.max(np.abs(a))<20000,'bad vector')
    return a
def unit(t):
    norm=np.linalg.norm(t)
    require(norm>1.e-7,'zero direction')
    return t/norm
def frame(normal,up):
    y=-unit(vec(normal))
    x=unit(np.cross(y,vec(up)))
    return np.column_stack((x,y,np.cross(x,y)))

def ray(mesh,x,z):
    # First visible surface on the ray from -Y. Use the actual triangles, not a box.
    best=None
    for row,v,f in mesh:
        tri=v[f]
        a,b,c=tri.transpose(1,0,2)
        u=b-a;w=c-a
        det=u[:,0]*w[:,2]-u[:,2]*w[:,0]
        safe=abs(det)>1.e-8
        det[~safe]=1
        s=((x-a[:,0])*w[:,2]-(z-a[:,2])*w[:,0])/det
        t=((z-a[:,2])*u[:,0]-(x-a[:,0])*u[:,2])/det
        ids=np.where(safe&(s>=-1.e-8)&(t>=-1.e-8)&(s+t<=1.00000001))[0]
        if len(ids):
            depth=a[:,1]+s*u[:,1]+t*w[:,1]
            j=ids[depth[ids].argmin()]
            if best is None or depth[j]<best[0]:
                normal=unit(np.cross(u[j],w[j]))
                if normal[1]>0:normal=-normal
                best=depth[j],normal,row['name']
    require(best is not None,f'outside surface {x}, {z}')
    y,n,name=best
    return dict(at=[x,float(y),z],normal=n.tolist(),on=name)

def selected(db,pool,ref,level,profile=None,names=None):
    owner,levels=resolve(db,ref,profile)
    rows=levels[level]
    if names is not None:
        require(isinstance(names,list) and 0<len(names)<=1024 and len(set(names))==len(names),'empty/duplicate selection')
        rows=[p for p in rows if p['name'] in names]
        require(len(rows)==len(names),'missing node in '+level)
    require(rows,'no representation in '+level+' for '+ref)
    return [(dict(p),*parse_piece(pool,p)) for p in rows]
def bounds(mesh):
    lows,highs=zip(*((v.min(0),v.max(0)) for _,v,f in mesh))
    return np.min(lows,0),np.max(highs,0)
def pivot(mesh,anchor):
    lo,hi=bounds(mesh)
    if anchor=='center':return (lo+hi)*.5
    if anchor=='back':return np.array([(lo[0]+hi[0])*.5,hi[1],(lo[2]+hi[2])*.5])
    if anchor=='origin':return np.zeros(3)
    return vec(anchor)
def affected(db,pool,config,level):
    keys(config,('schema','revision','base','add'),('level','names','colors','profile'))
    require(config['schema']=='equipment.mix/1' and config['revision']==db['revision'],'recipe revision')
    require(level in LEVELS and isinstance(config['add'],list) and len(config['add'])<=24,'assembly size')
    root=selected(db,pool,config['base'],level,config.get('profile'),config.get('names'))
    colors=config.get('colors',{})
    require(isinstance(colors,dict) and set(colors)<={r['name'] for r,_,_ in root},'missing colour target')
    for row,v,f in root:
        row['mat']=colors.get(row['name'],row['mat'])
        require(row['mat'] in MATS,'unknown material')
    result=[root]
    mounts=[]
    for i,add in enumerate(config['add']):
        keys(add,('part',),('profile','names','scale','anchor','normal','at','up','penetration','color','ray','on','turn'))
        mesh=selected(db,pool,add['part'],level,add.get('profile'),add.get('names'))
        if 'ray' in add:
            require('at' not in add and 'normal' not in add and len(add['ray'])==2,'ambiguous mount')
            place=ray(root,*add['ray'])
        else:
            require('at' in add and 'normal' in add,'missing point or normal')
            place={x:add[x] for x in ('at','normal','on') if x in add}
        if 'on' in place:require(place['on'] in {p['name'] for p,v,f in root},'missing support')
        n=unit(vec(place['normal']))
        up=add.get('up',[0,0,1] if abs(n[2])<.95 else [1,0,0])
        rot=frame(n,up)@Rotation.from_euler('y',numeric(add.get('turn',0),'turn',-360,360),degrees=True).as_matrix()
        scale=numeric(add.get('scale',1),'scale',.05,5)
        depth=numeric(add.get('penetration',1.5),'penetration',0,50)
        start=pivot(mesh,add.get('anchor','back'))
        offset=vec(place['at'])-n*depth-rot@start*scale
        batch=[]
        for row,v,f in mesh:
            if 'color'in add:
                require(add['color'] in MATS,'material')
                row['mat']=add['color']
            batch.append((row,v@rot.T*scale+offset,f))
        result.append(batch)
        mounts.append(dict(**place,part=add['part'],rotation=rot.tolist(),scale=scale,offset=offset.tolist()))
    return result,mounts

def glb(dest,sets):
    # Same coordinate conversion as the checked shield writer. Preserve each part's own name.
    sys.path.insert(0,str(USTYE/'workshop03'))
    from field import Writer,normalized
    w=Writer()
    mats={}
    for i,mesh in enumerate(sets):
        for j,(row,v,f) in enumerate(mesh):
            paint=row['mat']
            if paint not in mats:
                name,_,rgb,rough,metal=MATS[paint]
                color=[(int(rgb[k:k+2],16)/255)**2.2 for k in (0,2,4)]
                mats[paint]=len(w.j['materials'])
                w.j['materials'].append(dict(name=paint,doubleSided=True,pbrMetallicRoughness=dict(
                    baseColorFactor=color+[1],roughnessFactor=rough,metallicFactor=metal)))
            tri=v[f]
            a,b,c=tri.transpose(1,0,2)
            norm=normalized(np.cross(b-a,c-a))
            vertices=tri.reshape(-1,3)
            face=np.arange(len(vertices)).reshape(-1,3)
            w.mesh(f'G{i:02}_{j:03}',[w.primitive(vertices,face,np.repeat(norm,3,axis=0),mats[paint])])
            w.j['nodes'][-1]['extras']=dict(piece=row['name'],source=row['geo'],section=i)
    w.write(dest)
    test=Glb(dest)
    require(len(test.nodes)==sum(map(len,sets)),'lost part')
    for idx,(_,v,f) in enumerate(p for part in sets for p in part):
        x,t=test.mesh(idx)
        require(t.shape==f.shape and np.allclose(v[f],x[t],rtol=0,atol=.002),'GLB roundtrip')
def native(dest,sets,mounts,library,tool):
    # Use the signed Sculta texts only. Never pass a browser string to the evaluator.
    programs=read(library/'sources.json')
    parts={}
    for i,section in enumerate(sets):
        suffix=''
        if i:
            m=mounts[i-1]
            s=m['scale']
            xyz=Rotation.from_matrix(m['rotation']).as_euler('xyz',degrees=True)
            suffix=f' | scale({s},{s},{s})'+spin(*xyz)+shift(*m['offset'])
        for j,(row,v,f) in enumerate(section):
            expr=programs[row['expr']]
            require(sha_text(expr)==row['expr'] and 'load(' not in expr,'unsafe import')
            parts[f'G{i:02}_{j:03}']=expr+suffix
    source='units("m")\n'+'\n'.join(k+' = '+f for k,f in parts.items())+'\n'
    sculta(source,parts,dest,'model',tool.verify().path)
    bounds_by_name={k:[v.min(0),v.max(0)] for k,v,f in raw_parts(dest/'model.glb')}
    for i,section in enumerate(sets):
        for j,(_,v,f) in enumerate(section):
            require(np.allclose(bounds_by_name[f'G{i:02}_{j:03}'],[v.min(0),v.max(0)],rtol=0,atol=.015),'Sculta placement mismatch')
    return True

def emit(library,out,config,levels,mesh_only=False):
    db=payload(library/'stock.js','equipmentStock')
    pool=payload(library/'shapes.js','equipmentShapes')
    sets={l:affected(db,pool,config,l) for l in levels}
    native_levels={l for l,(batch,_) in sets.items() if not mesh_only
                   and all('expr' in r for section in batch for r,v,f in section)}
    tool=select() if native_levels else None
    fresh(out)
    save(out/'recipe.json',config)
    if tool:save(out/'tool.json',tool.passport())
    report={}
    for l,(batch,mounts) in sets.items():
        d=fresh(out/l)
        glb(d/'gear.glb',batch)
        strict=l in native_levels and native(d,batch,mounts,library,tool)
        save(d/'layers.json',dict(groups=[[p for p,v,f in section] for section in batch],placements=mounts))
        report[l]=dict(parts=sum(map(len,batch)),sculta=strict)
    return report
