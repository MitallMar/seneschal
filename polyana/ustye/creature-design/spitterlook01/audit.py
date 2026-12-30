"""Verify the comparison and compare protected buffers, Blender and importer results."""
import sys,json,hashlib,copy
from pathlib import Path
import cv2 as cv,numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[2]/'tools/capture01')]
from mesh import read,view
import camera,frame
from skin import sha,sheet,remap
def load(path):return json.loads(path.read_text(encoding='utf8'))
def check_glb(a,b):
    g,x=a;h,y=b
    assert len(g['buffers'])==len(h['buffers'])==1
    tex={i['bufferView'] for i in g['images']}
    assert tex=={8,9,10}
    assert [i for i in range(len(g['bufferViews']))if view(g,x,i)!=view(h,y,i)]==sorted(tex)
    def protected(obj):
        v=copy.deepcopy(obj)
        del v['buffers'][0]['byteLength']
        for i,k in enumerate(v['bufferViews']):
            k.pop('byteOffset',None)
            if i in tex:k.pop('byteLength')
        return v
    assert protected(g)==protected(h)
    return sum(k['byteLength'] for i,k in enumerate(g['bufferViews']) if i not in tex)
def regression(a,b):
    g,x=b
    data=bytearray(x)
    data[g['bufferViews'][0].get('byteOffset',0)]^=1
    altered=copy.deepcopy(g)
    altered['animations'][0]['name']='changed'
    for pair in [(g,data),(altered,x)]:
        try:check_glb(a,pair)
        except AssertionError:continue
        raise RuntimeError('Bad asset passed')
def check_asset(base,k,size=2048):
    folder=base/k
    ref=base/'O'
    data=load(folder/'scene.json')
    old=load(ref/'scene.json')
    assert all(data[p]==old[p] for p in ['geometry','poses'])
    paths=json.loads(next(l.split('SENESCHAL_PATHS ')[1]for l in (folder/'paths.log').read_text('utf8').splitlines()if l.startswith('SENESCHAL_PATHS ')))
    assert not paths['total'] and not paths['missing'] and not paths['manual']
    src=read(ref/'Spitter.glb')
    new=read(folder/'Spitter.glb')
    protected=check_glb(src,new)
    regression(src,new)
    info=load(folder/'glb.json')
    assert info==load(base.parents[1]/'Valve01/Test01/glb.json')
    assert sha(folder/'Spitter.glb')==sha(base/'Stand/stage'/k/'Spitter.glb')
    maps={}
    for im in new[0]['images']:
        label=im['name']
        srcfile=folder/(label[3:]+'.png')
        embedded=view(*new,im['bufferView'])
        assert data['maps'][label]==sha(srcfile)
        tex=cv.imdecode(np.frombuffer(embedded,'u1'),cv.IMREAD_COLOR)
        original=cv.imdecode(np.fromfile(srcfile,'u1'),cv.IMREAD_COLOR)
        stand=cv.imdecode(np.fromfile(base/'Stand/stage'/k/('Spitter_'+label+'.png'),'u1'),cv.IMREAD_COLOR)
        assert np.array_equal(tex,stand) and np.array_equal(tex,original)
        assert tex.shape==(size,size,3)
        if label=='M6_ORM':assert not tex[:,:,0].any()
        maps[label]=sha(srcfile)
    report=load(folder/'lab/imported.json')
    assert report==load(ref/'lab/imported.json')==load(base.parents[1]/'Valve01/Test01/lab/imported.json')
    assert len(report['bones'])==10 and len(report['clips'])==8
    for v in report['clips'].values():assert v['tracks']==40 and v['morph_tracks']==10
    for i in report['meshes']:assert i['skin'] and all(i['maps'])
    samples=sum(v['ticks']+1 for v in report['clips'].values())
    assert samples==1628
    bins={p.name:sha(p) for p in (ref/'lab').glob('*.bin')}
    assert len(bins)==14
    for other in (folder/'lab',base.parents[1]/'Valve01/Test01/lab'):
        assert all(sha(other/f)==h for f,h in bins.items())
    pairs=0
    for q in (ref/'studio').glob('*.png'):
        a,b=frame.read(q),frame.read(folder/'studio'/q.name)
        assert a['conditions']==b['conditions'] and a['frame']==b['frame'] and camera.compare(a,b)['same_pixel_map']
        pairs+=1
    assert pairs==10
    return dict(glb=sha(folder/'Spitter.glb'),blend=sha(folder/'Spitter.blend'),maps=maps,protected_bytes=protected,
                protected_views=len(new[0]['bufferViews'])-3,godot_bins=len(bins),samples=samples,studio_pairs=pairs)
def wrinkles(base):
    info=load(base/'B/lab/imported.json')
    labels=[(item['name'],k)for item in info['meshes']for k in item['keys']]
    def weights(clip):
        a=np.fromfile(base/'B/lab'/(clip+'.bin'),'<f').reshape(-1,130)[:,120:]
        return np.stack([np.column_stack([a[:,labels.index((m,k))]for k in ('Inflate','Gather','Empty','Unfold')])for m in ('Bellows_L','Bellows_R')],axis=1)
    records=0
    worst=0.
    neutral=0
    effects={}
    for folder in ['Close','Game','Motion','Fold']:
        d=base/folder
        jobs={a['id']:weights(a['clip'])for a in load(d/'jobs.json')}
        for name,box,result in load(d/'report.json')['data']:
            key,k,t=name.split('-')
            if k!='C':continue
            u=jobs[key][int(t)]
            expected=np.column_stack([u[:,0],u[:,1]*.54+u[:,2]+u[:,3]*.32])
            worst=max(worst,float(abs(expected-np.array(result)).max()))
            records+=1
            if key=='flinch':assert abs(result[0][1]-result[1][1])>.05
            if int(t) in (0,80,110):
                def pic(k):return cv.imdecode(np.fromfile(d/(key+'-'+k+'-'+t+'.png'),'u1'),cv.IMREAD_UNCHANGED)
                a,b=pic('B'),pic('C')
                assert np.array_equal(a[:,:,3],b[:,:,3])
                delta=cv.absdiff(a,b)[:,:,:3]
                if int(t)==0:neutral=max(neutral,int(delta.max()))
                else:
                    n=int((delta.max(-1)>3).sum())
                    assert n>45,(key,t,n)
                    if key in ['live','150','200','300']:effects[key+'-'+t]=n
    assert worst<1e-5 and neutral<=2,(worst,neutral)
    return dict(states_checked=records,max_state_error=worst,max_idle_byte=neutral,pixels_changed_over_3=effects)
def anisotropic(w):
    orig=w/'Second/Close/silver-B-080.png'
    new=w/'Second/Aniso/silver-B-080.png'
    assert camera.compare(frame.read(orig),frame.read(new))['same_pixel_map']
    stats=[]
    for p in [orig,new]:
        image=cv.imdecode(np.fromfile(p,'u1'),0).astype('f')[715:746,405:490]
        stats.append(float(np.abs(image-cv.GaussianBlur(image,(0,0),2)).mean()))
    return stats
def test_uv(w):
    x,y=np.meshgrid(np.linspace(.1,.83,110,dtype='f'),np.linspace(.1,.82,140,dtype='f'))
    s=sheet(w/'samples/reef.png')
    result={'version':cv.__version__}
    for key,mode in [('reflect',cv.BORDER_REFLECT_101),('wrap',cv.BORDER_WRAP)]:
        scores=[]
        for n in (0,1,2,3,5):
            direct=cv.remap(s,x*1024,(y+n)*1024,cv.INTER_CUBIC,borderMode=mode)
            fixed=remap(s,x,y+n,mode)
            scores.append([n,float(direct[:,:,0].std(axis=0).mean()),float(fixed[:,:,0].std(axis=0).mean())])
        assert all(v[2]>.9 for v in scores)
        result[key]=scores
    return result
if __name__=='__main__':
    base=Path(sys.argv[1])
    w=base.parent
    assert sha(base/'O/Spitter.glb')==sha(w.parent/'Valve01/Test01/Spitter.glb')=='02564fc5ce7a2c471cab40091e0466fc77cb976692f097d8ae3987da7c7f2495'
    assert sha(w.parent/'Valve01/Test01/Valve.blend')=='72f4bfca42bce56641586ecba1277294e744d519da9332c8d86953033dcf3980'
    info=dict(original=sha(base/'O/Spitter.glb'),samples={p.stem:sha(p)for p in (w/'samples').glob('*.png')})
    for key in 'AB':info[key]=check_asset(base,key)
    info['wrinkle']=sha(base/'B/Wrinkle.png')
    info['live']=wrinkles(base)
    info['uv_control']=test_uv(w)
    if (w/'Second/Aniso').is_dir():info['filter_control']=anisotropic(w)
    info['camera']={k:load(base/k/'verified.json')for k in ['Close','Game','Motion','Film','Fold','Sweep']}
    lamps=[frame.read(base/'Sweep'/('light-B-%03d.png'%i)) for i in range(240)]
    assert len(set(q['frame']for q in lamps))==1 and len(set(tuple(q['conditions']['key_position'])for q in lamps))==240
    info['light']=load(base/'review/light.json')
    assert sha(base/'Light.mp4')==info['light']['sha256']
    info['film']=load(base/'review/film.json')
    assert sha(base/'Spitter.mp4')==info['film']['sha256']
    (base/'review/audit.json').write_text(json.dumps(info,indent=2))
    print(json.dumps(info['live']),info.get('filter_control'),info['A']['protected_bytes'])
