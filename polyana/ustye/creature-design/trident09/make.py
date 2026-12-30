"""Bake the chosen Trident08 B preview into a new GLB with the original skeleton."""
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident07'))
import audit as A
from casework import fade

PIN='9e985e792e8aaa387f036bb2a0fd66b1c25cdf20fd220e054a4de3f5f07f7047'
FORMS={'L':'0d02160c0a3173a35144c8a4d34415bce4f5c9737887d8968c9c766ab3e9e3f4',
       'R':'ee03d1f001b4a73607dd5dbefd008605cfc4d6e9e69f480020a58fb3f1f387bf'}

def run(source,model,preview,out):
    old=source/'Trident07.glb'
    book=json.loads(model.read_text('utf8'))
    assert book['sha']==A.sha(old)==PIN
    g=A.GLB(old);g.bin=bytearray(g.bin)
    touched=set()
    for side in ['L','R']:
        path=preview/('form1.'+side+'.bin')
        assert A.sha(path)==FORMS[side]
        raw=path.read_bytes()
        ob=next(node for node in g.nodes if 'mesh' in node and node['name']=='Membrane.'+side)
        attrs=g.doc['meshes'][ob['mesh']]['primitives'][0]['attributes']
        at=0
        for key in ['POSITION','NORMAL','JOINTS_0','WEIGHTS_0']:
            acc=attrs[key]
            a=g.array(acc)
            value=np.frombuffer(raw,a.dtype,a.size,at).reshape(a.shape)
            assert np.isfinite(value).all()
            a[:]=value;at+=a.nbytes;touched.add(acc)
            if key=='POSITION':
                g.doc['accessors'][acc].update(min=a.min(0).tolist(),max=a.max(0).tolist())
        assert at==len(raw)
    for name,anim in g.clips.items():
        count=0
        for ch in anim['channels']:
            target=ch['target']
            tag=g.nodes[target['node']]['name']
            if target['path']!='rotation' or tag.split('.')[0] not in ('PleatA','PleatB'):continue
            ray,k,side=tag.split('.')
            if k not in ('04','05'):continue
            sampler=anim['samplers'][ch['sampler']]
            dest=sampler['output']
            assert dest not in touched
            touched.add(dest);count+=1
            q=g.array(dest)
            f=np.rint(g.array(sampler['input'])[:,0].astype(float)*60.)
            if name not in ('Unfurl','Left' if side=='L' else 'Right'):f*=0
            else:assert np.array_equal(f,np.arange(217))
            amount=1.-fade(f,53.,72.)+fade(f,142.,171.)
            deg=amount*(6. if ray=='PleatA' else 4.)
            rot=Rotation.from_quat(q)*Rotation.from_euler('x',deg[:,None],degrees=True)
            result=rot.as_quat()
            result[np.sum(result*q,axis=1)<0]*=-1.
            result[amount==0]=q[amount==0]
            q[:]=result
        assert count==8
    assert len(touched)==40
    g.doc['asset']['generator']='M4 Trident09 / B'
    g.doc['scenes'][0]['name']='Trident09'
    out.mkdir(exist_ok=False)
    new=out/'Trident09.glb'
    g.save(new)
    book.update(sha=A.sha(new),stem='Trident09',parent=PIN,contours=FORMS)
    A.dump(out/'model.json',book)
    print(new.name,book['sha'],new.stat().st_size,flush=True)
if __name__=='__main__':run(*map(Path,sys.argv[1:5]))
