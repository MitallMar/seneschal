"""One self-contained offline viewer. Only numeric proxy poses and primitives are embedded."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
def flatten(x):
    return x.reshape(len(x),-1)
def pack():
    info={'rings':rings.tolist(),'wide':wide.tolist(),'balls':balls.tolist(),'claws':claws.tolist(),
          'clips':{}, 'rest':{s:serial(origins(s)) for s in 'LR'}}
    scan=read(review/'scan.json')
    for name in protected['added'][:6]+['run','start','trotRun','trot','runTrot','stop','trotWalk','trotOut']:
        ids,f,_,yaw=clip(name)
        c=info['clips'][name]={'n':len(f),'yaw':serial(yaw),'legs':{}}
        c['events']={e['name']:round(e['t']*240) for e in book['clips'][name]['events']}
        for s in 'LR':
            p=position(name,s)[0]
            r=rotations(name,s)
            variants,dc,dt=adapt(name,s,p,r)
            w,wr=variants['wrist']
            t,tr=variants['toe']
            assert np.array_equal(p[:,[0,3,4]],w[:,[0,3,4]]) and np.array_equal(p[:,:4],t[:,:4])
            keep=support(name,s)
            assert np.array_equal(p[keep],w[keep]) and np.array_equal(p[keep],t[keep])
            peak=scan[name][s].get('frame',np.argmax(bends(p)[:,1])/4)
            rows=np.column_stack([flatten(p),flatten(r),flatten(w[:,1:3]),flatten(wr[:,:3]),
                                  flatten(t[:,4]),flatten(tr[:,3]),keep.astype(float)])
            assert rows.shape==(len(f),97) and np.isfinite(rows).all()
            c['legs'][s]={'data':np.round(rows,7).tolist(),'peak':int(peak*4)}
            leg=c['legs'][s]
            for label,strength in [('low',.55),('high',1.)]:
                alt=adapt(name,s,p,r,strength)[0]
                w,wr=alt['wrist']
                assert np.array_equal(w[keep],p[keep]) and np.array_equal(w[:,[0,3,4]],p[:,[0,3,4]])
                assert norm(np.diff(w,axis=1)).shape==(len(f),4)
                assert np.max(np.abs(norm(np.diff(w,axis=1))-norm(np.diff(p,axis=1))))<1e-6
                extra=np.column_stack([flatten(w[:,1:3]),flatten(wr[:,:3])])
                assert extra.shape==(len(f),33) and np.isfinite(extra).all()
                leg[label]=np.round(extra,7).tolist()
    return info
if __name__=='__main__':
    source=Path(__file__).parent
    template=(source/'viewer.html').read_text(encoding='utf8')
    data=json.dumps(pack(),ensure_ascii=False,allow_nan=False,separators=(',',':'))
    page=template.replace('/*POSES*/',data).replace('/*STUDIO*/',(source/'studio.js').read_text(encoding='utf8'))
    assert '/*POSES*/' not in page and '/*STUDIO*/' not in page
    (root/'index.html').write_text(page,encoding='utf8')
    print('viewer',len(page))
