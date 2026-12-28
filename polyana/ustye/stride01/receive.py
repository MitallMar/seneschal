"""One private Godot receiver. Dump actual global poses with the external path applied once."""
import shutil,sys
from rig import *
from bench import import_models,engine,exe

def receiver(work,base,qa,keys):
    stage=qa/'stage'
    stage.mkdir(parents=True,exist_ok=False)
    (qa/'tmp').mkdir()
    shutil.copyfile(ROOT.parent/'workshop/project.godot',stage/'project.godot')
    initial=(ROOT.parent/'workshop/mocap04/probe.gd').read_text(encoding='utf-8-sig')
    s=initial.index('            var f=1.5')
    e=initial.index('            pl.seek',s)
    code=initial[:s]+'''            var loc=route.root[k]
            actor.position=Vector3(loc[1],0.,loc[2])
            actor.rotation.y=loc[3]
'''+initial[e:]
    (stage/'probe.gd').write_text(code.replace('MOCAP04','STRIDE'),encoding='utf-8')
    models={}
    for key in keys:
        src=base/key
        route=read(src/'route.json')
        glb=src/(key+'.glb')
        shutil.copyfile(glb,stage/glb.name)
        assert digest(glb)==digest(stage/glb.name)
        names,parent=bones(decode(glb)[0])
        models[key]=dict(scale=route['parent_scale'],sha=digest(glb),clips={n:dict(root=c['root'],keys=round(c['duration']*30)+1) for n,c in route['clips'].items()})
    write(stage/'plan.json',dict(names=names,parent=parent,models=models))
    import_models(exe(work),qa)
    engine(exe(work),qa,'measure',['--headless','--script','res://probe.gd','--',qa.as_posix()],'STRIDE OK '+str(len(keys)))
    print('OK',list(keys),flush=True)

def result(qa,key):
    info=read(qa/'measured.json')[key]
    meta=read(qa/'stage/plan.json')['models'][key]
    data=np.fromfile(qa/(key+'.bin'),dtype='<f4').astype(float)
    n=info['vertices']
    inv=data[:408].reshape(34,4,3)
    v=data[408:408+4*n].reshape(-1,4)
    at=408+4*n
    m=np.tile(I,(34,1,1))
    m[:,:3,:3]=tr(inv[:,:3])
    m[:,:3,3]=inv[:,3]
    samples={}
    for name,row in info['clips'].items():
        t=row['n']
        end=at+420*t
        q=data[at:end].reshape(t,35,4,3)
        at=end
        full=m4(tr(q[:,:,:3]),q[:,:,3])
        asset=C.T@full[:,1:]@m@C
        local=C.T@full[:,1:]
        path=C.T@full[:,0]@C
        samples[name]=(asset,local,path)
    assert at==len(data)
    return info,v[:,:3]@ROT,v[:,3].astype(int),samples

if __name__=='__main__':receiver(*map(Path,sys.argv[1:4]),sys.argv[4:] or KEYS)
