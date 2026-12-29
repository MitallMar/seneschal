"""Confirm material packing, unchanged controls, matching poses and native images."""
import json,sys,struct,hashlib
from pathlib import Path
import cv2 as cv
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'tools/capture01'))
import camera,frame

def glb(file):
    b=file.read_bytes()
    length=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+length]); binary=b[length+28:]
    def view(index):
        v=doc['bufferViews'][index]
        start=v.get('byteOffset',0)
        return binary[start:start+v['byteLength']]
    def a(i):
        rec=doc['accessors'][i]
        return view(rec['bufferView'])
    anim={}
    for clip in doc['animations']:
        for channel in clip['channels']:
            bone=doc['nodes'][channel['target']['node']]['name']
            k=(clip['name'],bone,channel['target']['path'])
            samp=clip['samplers'][channel['sampler']]
            anim[k]=(samp.get('interpolation','LINEAR'),a(samp['input']),a(samp['output']))
    skin=doc['skins'][0]
    names=[doc['nodes'][idx]['name'] for idx in skin['joints']]
    return doc,anim,names,a(skin['inverseBindMatrices']),view

def compare(w):
    old,a,names,rest,_=glb(w/'source/Petlya.glb')
    d,b,other,bind,get=glb(w/'lip/Petlya.glb')
    assert set(a)==set(b) and names==other
    mr=[]
    for k in a:
        assert a[k][:2]==b[k][:2]
        mr.append(float(np.max(abs(np.frombuffer(a[k][2],'<f4')-np.frombuffer(b[k][2],'<f4')))))
    diff=float(np.max(abs(np.frombuffer(rest,'<f4')-np.frombuffer(bind,'<f4'))))
    print('Tracks',len(b),max(mr),'rest',diff,flush=True)
    stats=dict(rest=diff,max_component_change=max(mr),tracks=len(b),binds=len(other))
    assert max(mr)<1.e-5 and diff<1.e-5
    mat=d['materials'][0]
    assert mat['pbrMetallicRoughness']['metallicRoughnessTexture']['index']==mat['occlusionTexture']['index']
    for img in d['images']:
        raw=get(img['bufferView'])
        pixels=cv.imdecode(np.frombuffer(raw,'u1'),cv.IMREAD_COLOR)
        name=img['name']
        src=cv.imread(str(w/'maps'/(name+'.png')))
        err=int(np.max(cv.absdiff(pixels,src)))
        assert pixels.shape==(4096,1024,3)
        print(name,'map max error',err,flush=True)
        assert err<=1
        stats[name]=err
    pairs={}
    olddir=Path(sys.argv[2])
    for key in ['Petlya','open','contact','anchor','overhead','sweep','face','release']:
        before=olddir/'stills'/(key+'.png')
        after=w/'lip/stills'/(key+'.png')
        spec1,r=camera.decode(before);spec2,v=camera.decode(after)
        report=camera.compare(spec1,spec2)
        assert report['same_pixel_map'] and set(report['different'])<=set(['scene'])
        change=float(cv.absdiff(r,v).mean())
        assert change>0.
        pairs[key]=round(change,3)
    print('Matched shots',pairs)
    stats['pairs']=pairs
    for folder,count in [('lip/engine2/frames',25),('gallery02',7)]:
        frames=list((w/folder).glob('*.png'));assert len(frames)==count
        for source in frames:frame.read(source)
    read=json.loads((w/'lip/engine2/checked.json').read_text())
    assert read['file']==hashlib.sha256((w/'lip/Petlya.glb').read_bytes()).hexdigest()
    for clip,count in [('M5_Cinch',301),('M5_Wait',169)]:
        surf=json.loads((w/'lip/surface.json').read_text())['actions'][clip]
        ext=surf['extrema']
        assert surf['frames']==count and ext['floor'][0]>=0.
        assert not any(key.startswith(('gauge:','stone:','lower-shale','fold:','cross:','jaw-socket','horns')) for key in ext)
        assert max(abs(ext['negative_max_'+k][0]) for k in ['anchor_motion','hook_motion','link_error'])<.00001
        if clip=='M5_Cinch':assert all(0<=ext['sample-gap:'+s][0]<.0011 for s in ('1','-1'))
        a=read['actions'][clip]
        assert a['lowest_m']>=0 and a['peak_diff_m']<.0005 and a['max_anchor_shift_m']<.00001
    (w/'lip/audit.json').write_text(json.dumps(stats,indent=2))
    print('PASS')
if __name__=='__main__':compare(Path(sys.argv[1]))
