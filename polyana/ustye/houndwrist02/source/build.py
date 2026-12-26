"""One private working copy. Modify exactly eight quaternion tracks of leapLeft180."""
from pathlib import Path
import sys,hashlib,struct,json
import numpy as np
from scipy.spatial.transform import Rotation as Rot
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(home.parent/'HoundWrist01/source'))
from line import versions,main,glb,data,bones,names,book,support,origins,gd,lab,norm
folder=home/'40-stage/Stand/Hound'
def digest(b):return hashlib.sha256(b).hexdigest()
raw=(folder/'Original.glb').read_bytes()
assert raw==glb and main=='leapLeft180' and len(data['animations'])==33
assert (folder/'motion.json').read_bytes()==(lab/'v02/motion.json').read_bytes()
assert (home/'review/baseline.json').exists()
start=28+struct.unpack_from('<I',glb,12)[0]
assert len(glb)==start+data['buffers'][0]['byteLength']
def region(i):
    a=data['accessors'][i]
    b=data['bufferViews'][a['bufferView']]
    assert 'byteStride' not in b and 'sparse' not in a and a['componentType']==5126
    cols=dict(VEC4=4,VEC3=3,MAT4=16,SCALAR=1)[a['type']]
    off=start+b.get('byteOffset',0)+a.get('byteOffset',0)
    return off,a['count'],cols
def values(i,buf=raw):
    off,n,w=region(i)
    return np.frombuffer(buf,dtype='<f4',count=n*w,offset=off).reshape(n,w)
def channels(a):
    for c in a['channels']:
        node=data['nodes'][c['target']['node']]['name']
        sampler=a['samplers'][c['sampler']]
        yield (node,c['target']['path']),sampler
def clearance(p,r,s):
    from trial import smooth,swing,unit,bends

    frames=np.arange(len(p))/4
    first,last,amount=(11,33,4.) if s=='L' else (12,34,-10.)
    g=smooth((frames-first)/6)*smooth((last-frames)/6)
    target=p.copy()
    rot=r.copy()
    delta=Rot.from_rotvec(unit(p[:,3]-p[:,0])*np.radians(g*amount)[:,None])
    for i in [1,2]:
        target[:,i]=p[:,0]+delta.apply(p[:,i]-p[:,0])
    for i in range(3):
        rot[:,i]=swing(p[:,i+1]-p[:,i],target[:,i+1]-target[:,i])@r[:,i]
    target[g==0]=p[g==0]
    rot[g==0]=r[g==0]
    assert np.abs(bends(target)[:,1]-bends(p)[:,1]).max()<1.e-5
    return target,rot

def build():
    extra='--clear' in sys.argv
    out=bytearray(raw)
    allowed=np.zeros(len(out),bool)
    parents={data['nodes'][ch]['name']:n['name'] for n in data['nodes'] for ch in n.get('children',[])}
    action=next(a for a in data['animations'] if a['name']==main)
    tracks=dict(channels(action))
    assert len(tracks)==96
    world={}
    def absolute(name):
        if name not in world:
            node=next(n for n in data['nodes'] if n['name']==name)
            local=Rot.from_quat(values(tracks[name,'rotation']['output'])).as_matrix() if (name,'rotation') in tracks else Rot.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()
            world[name]=absolute(parents[name])@local if name in parents else local
        return world[name]
    binds=values(data['skins'][0]['inverseBindMatrices']).reshape(32,4,4).transpose(0,2,1)
    B=np.array([[1,0,0],[0,0,-1],[0,1,0]])
    changed={}
    for s in 'LR':
        group=versions(main,s)
        p0,r0=group['raw']
        p,r=group['12']
        if extra:p,r=clearance(p,r,s)
        old=r0[::4]
        new=r[::4]
        moving=np.any(p0[::4]!=p[::4],axis=(1,2))
        assert not np.any(moving & support(main,s)[::4])
        assert np.array_equal(p[:,[0,3,4]],p0[:,[0,3,4]])
        par=absolute('Scap'+s)
        for j,bone in enumerate(bones):
            name=bone+s
            track=tracks[name,'rotation']
            assert track['interpolation']=='LINEAR'
            assert np.max(np.abs(values(track['input']).ravel()-np.arange(46)/60))<1e-6
            idx=track['output']
            assert sum(smp['output']==idx for a in data['animations'] for smp in a['samplers'])==1
            prev=absolute(name)
            global_skin=prev@binds[names.index(name),:3,:3]
            assert np.max(abs(B@global_skin@B.T-old[:,j]))<.00002
            correction=Rot.from_matrix(B.T@(new[:,j]@old[:,j].transpose(0,2,1))@B).as_matrix()
            goal=correction@prev
            key=Rot.from_matrix(par.transpose(0,2,1)@goal).as_quat()
            original=values(idx)
            key[np.sum(original*key,axis=1)<0]*=-1
            assert np.min(np.abs(np.sum(key[:-1]*key[1:],axis=1)))>.90
            off,n,w=region(idx)
            assert n==46 and w==4
            output=values(idx,out)
            output[moving]=key[moving]
            for k in np.flatnonzero(moving):allowed[off+16*k:off+16*(k+1)]=True
            assert np.array_equal(output[~moving],original[~moving])
            assert np.max(abs(norm(output)-1))<2e-6
            changed[name]=np.flatnonzero(np.any(original!=output,axis=1)).tolist()
            par=goal
    diff=np.frombuffer(out,'u1')!=np.frombuffer(raw,'u1')
    assert not (diff&~allowed).any() and diff.sum()>1000 and not diff[:start].any()
    assert len(changed)==8 and all(changed.values())
    for a in data['animations']:
        for (node,path),sampler in channels(a):
            if a['name']==main and path=='rotation' and node in changed:continue
            for key in ['input','output']:
                index=sampler[key]
                assert np.array_equal(values(index),values(index,out))
    target=folder/('Clear.glb' if extra else 'Hound.glb')
    if target.exists():assert target.read_bytes()==out
    else:target.write_bytes(out)
    assert target.read_bytes()==out
    info=dict(sha256=digest(out),control=digest(raw),sidecar=digest((folder/'motion.json').read_bytes()),
              clip=main,changed=changed,modified_bytes=int(diff.sum()),size=len(raw),
              unchanged=[a['name'] for a in data['animations'] if a['name']!=main])
    (home/('review/clear_protection.json' if extra else 'review/protection.json')).write_text(json.dumps(info,indent=2))
    print('PASS',target.name,info['sha256'],info['modified_bytes'],'bytes',len(info['unchanged']),'protected animations',
          {k:(v[0],v[-1]) for k,v in changed.items()})
if __name__=='__main__':build()
