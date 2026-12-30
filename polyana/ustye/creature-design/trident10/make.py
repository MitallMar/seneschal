"""Build three independently reusable clips. Retain all original mesh/skin buffers."""
from pathlib import Path
import numpy as np
import sys,json,copy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import motion as M
from motion import A,GLB,inverse,quats

def build(source,out,period=M.BEAT):
    stem='Trident11' if period==6 else 'Trident10'
    base=source/'Trident09.glb'
    assert M.sha(base)==M.PIN
    g,b,data=A.parts(source)
    doc=copy.deepcopy(g.doc)
    start=min(s[k] for a in doc['animations'] for s in a['samplers'] for k in ('input','output'))
    first=doc['accessors'][start]['bufferView']
    cut=doc['bufferViews'][first]['byteOffset']
    assert all(v['bufferView']<first for v in doc['images'])
    assert all(i<start for ob in doc['meshes'] for a in ob['primitives'] for i in [*a['attributes'].values(),a['indices']])
    doc['bufferViews']=doc['bufferViews'][:first]
    doc['accessors']=doc['accessors'][:start]
    doc['animations']=[]
    doc['asset']['generator']='M4 '+stem+' / Flight'
    doc['scenes'][0]['name']=stem
    buf=bytearray(g.bin[:cut])
    def add(data,ty,bounds=False):
        a=np.ascontiguousarray(data,dtype='<f4')
        assert np.isfinite(a).all() and len(buf)%4==0
        j=len(doc['bufferViews'])
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes))
        buf.extend(a.tobytes())
        desc=dict(bufferView=j,componentType=5126,count=len(a),type=ty)
        if bounds:desc.update(min=[float(a.min())],max=[float(a.max())])
        doc['accessors'].append(desc)
        return len(doc['accessors'])-1
    rest=np.linalg.inv(g.bind)
    rest[:,:3,3]*=1000
    tracks={};count={}
    for name,length in M.LENGTHS.items():
        skin=M.motion(g,b,name,period)
        world=skin@rest
        local=world.copy()
        local[:,1:]=inverse(world[:,np.array(g.parent)[1:]])@world[:,1:]
        anim=dict(name=name,channels=[],samplers=[])
        times=add(np.arange(length+1)/M.FPS,'SCALAR',True)
        ends=add(np.array([0,length/M.FPS]),'SCALAR',True)
        count[name]=0
        for j,label in enumerate(g.names):
            q=quats(local[:,j,:3,:3])
            loc=local[:,j,:3,3]/1000
            bind=np.asarray(g.nodes[j]['translation'])
            if label not in ('Root','Cover.L','Cover.R'):
                assert np.max(abs(loc-bind))<.000002,label
                loc=np.tile(bind,(len(q),1))
            for path,a,ty in [('rotation',q,'VEC4'),('translation',loc,'VEC3')]:
                if path=='translation' and np.max(abs(a-bind))<1.e-9:continue
                small=np.ptp(a,axis=0).max()<2.e-7
                key=add(a[[0,-1]] if small else a,ty)
                anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=j,path=path)))
                anim['samplers'].append(dict(input=ends if small else times,output=key,interpolation='LINEAR'))
                count[name]+=2 if small else len(a)
        doc['animations'].append(anim)
        tracks[name]=skin
    for a,z in [('Takeoff','Hover'),('Hover','Hover'),('Hover','Dive'),('Dive','Hover')]:
        assert np.max(abs(tracks[a][-1]-tracks[z][0]))<.001
    doc['buffers']=[dict(byteLength=len(buf))]
    out.mkdir(exist_ok=False)
    file=out/(stem+'.glb')
    GLB.save(None,file,doc=doc,binary=buf)
    new=GLB(file)
    assert new.names==g.names and new.bin[:cut]==g.bin[:cut] and np.array_equal(new.bind,g.bind)
    assert all(g.doc[k]==new.doc[k] for k in ['nodes','skins','materials','meshes','images','textures'])
    for name,length in M.LENGTHS.items():
        check=A.frames(new,name,np.arange(length+1)/M.FPS)
        assert np.max(abs(check-tracks[name]))<.01,np.max(abs(check-tracks[name]))
    hit=A.frames(new,'Dive',[M.HIT/M.FPS])[0]
    x=A.locate(data['Body'],hit)
    idx=x[:,1].argmin()
    assert data['Body'][2][idx,0]==new.names.index('Sting')
    point=x[idx]
    book=dict(stem=stem,source=M.PIN,sha=M.sha(file),preservedBytes=cut,keys=count,
        clips=M.LENGTHS,hit=M.HIT,lift=M.LIFT,ground=M.GROUND,beat=period,target=point.tolist(),point=int(idx),
        **{k:b[k] for k in ('joints','parents','groups','heads','tips','parts','vertices','triangles','bones')})
    M.dump(out/'model.json',book)
    print(file.name,book['sha'][:12],point.round(2),book['keys'],file.stat().st_size)
if __name__=='__main__':build(*map(Path,sys.argv[1:3]),period=int(sys.argv[3]) if len(sys.argv)>3 else M.BEAT)
