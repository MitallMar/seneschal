"""Controls for the carrier math, source isolation, cache and original 02 frame."""
from forge import work,finish,sources
from roots import *
from sling import Sling,section
from carry import apply
from field import bend
from equipment.common import fresh
import shutil,numpy as np,subprocess,copy,uuid,sys
from PIL import Image

def baseline(dest,views):
    from stand import run
    src=ART/'Workshop02/v01/room'
    room=fresh(dest/'room')
    for f in ('shield.gd','project.godot'):shutil.copyfile(src/f,room/f)
    cfg=read(src/'cast.json')
    for row in [*cfg['actors'],*[e for x in cfg['pieces'].values() for e in x]]:
        for k,v in row.items():row[k]=Path(os.path.relpath((src/v).resolve(),room)).as_posix()
    save(room/'cast.json',cfg)
    shots=[dict(id=f'{i}_0_'+key,person=j,item='pleten',az=az,el=el,frame=0,size=[2.42,2.1][i])
        for i,j in [(0,0),(1,2)] for key,az,el in [('light0',25,3),('cloth0',127,8)]]
    run(room,dest/'baseline',shots,'1600x1000')
    results={}
    for s in shots:
        key=s['id']+'.png'
        old,current=[np.asarray(Image.open(path),float) for path in [dest/'baseline'/key,views/key]]
        err=np.abs(old-current)
        results[key]=dict(mae=round(float(err.mean()),6),maximum=int(err.max()))
        require(err.mean()<.15,'02 mismatch '+key)
    return results

def controls(dest):
    # A thin band that would miss a long, crossing face in a vertex-only search.
    p=section(np.array([[[0.,0.,0.],[8.,8.,0.],[8.,0.,1.]]]),4.,2.)
    require(len(p)==4 and p[:,1].max()==5.,'clipped support')
    calls=[]
    def create(folder):
        calls.append(True)
        (folder/'trial.txt').write_text('original','utf8')
        return dict(ok=True)
    s=Store(dest/'cache')
    def one(inputs):return s.run('trial','a',inputs,[D/'test03.py'],create)
    a=one({'size':'B'})
    require(one({'size':'B'}).key==a.key and len(calls)==1,'false miss')
    # Only the disposable negative-control file is changed.
    a.at('trial.txt').write_text('changed','utf8')
    require(one({'size':'B'}).path!=a.path and len(calls)==2 and s.events[-1]['reason']=='invalid','corruption accepted')
    require(one({'size':'A'}).key!=a.key and len(calls)==3,'recipe not tracked')
    bad=copy.deepcopy(CARD)
    bad['fittings']['orc_m']['bands']=[.05,.10]
    sample=dest/'rejected.json'
    save(sample,bad)
    env=dict(os.environ,W03_CARD=str(sample))
    p=subprocess.run([sys.executable,'-B',D/'forge.py','--through','stand'],env=env,capture_output=True,timeout=60)
    require(p.returncode and b'bands outside supported range' in p.stderr,'out-of-range recipe not rejected')
    # Ensure only the matching profile changes, and that original wicker maps survive.
    variant=copy.deepcopy(CARD)
    variant['fittings']['orc_m']['bands'][0]+=.01
    base=Sling('orc_m',True)
    sl=Sling('orc_m',True,variant)
    require(2.9<sl.pads[0][0]-base.pads[0][0]<3.2,'station change')
    for c,fit in CARD['fittings'].items():
        for lod in (False,True):
            source=item(c,lod)
            tag='lod' if lod else 'detail'
            g=Glb(source)
            out=Glb(STAND/'assets'/c/tag/'panel.glb')
            require([g.block(im['bufferView']) for im in g.j['images']]==
                    [out.block(im['bufferView']) for im in out.j['images']],'maps changed')
            v,f=out.mesh()
            tri=v[f]
            area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
            require(area.min()>.00001 and np.isfinite(v).all() and f.max()<len(v),'bad panel')
            require(np.ptp(v[:,0])<fit['width']+5 and np.ptp(v[:,2])<fit['height']+5,'rim oversize')
            q=v[:,1]-v[:,0]**2*4*CARD['shield']['curve']/fit['width']
            require(q.max()<14,'central hook still present')
    return dict(cache=[e['reason'] for e in s.events],rejected=True,station_change_mm=round(sl.pads[0][0]-base.pads[0][0],3))

if __name__=='__main__':
    dest=fresh(WORK/('controls-'+uuid.uuid4().hex[:8]))
    store=Store(WORK/'store')
    stages=work(store,'stand')
    STAND=stages['stand'].path
    finish(store,stages)
    print(dest.name,flush=True)
    result=controls(dest)
    if len(sys.argv)>1:result['reference']=baseline(dest,Path(sys.argv[1]))
    save(dest/'results.json',result)
    print(result)
