"""Isolated HoundTurn02. Modify only the eight foreleg rotations per leap."""
from pathlib import Path
import sys,hashlib,struct,json
import numpy as np
from scipy.spatial.transform import Rotation as Rot
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(home.parents[1]/'qa/HoundWrist01/source'))
from line import versions,jumps,glb,data,bones,names,book,support,origins,gd,lab,norm
folder=home/'40-stage/Stand/Hound'
def digest(b):return hashlib.sha256(b).hexdigest()
raw=(folder/'Original.glb').read_bytes()
assert raw==glb and len(jumps)==6 and len(data['animations'])==33
assert (folder/'motion.json').read_bytes()==(lab/'v02/motion.json').read_bytes()
assert (home/'review/reference.json').exists()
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
def clearance(p,r,s,main):
    from trial import smooth,swing,unit,bends

    frames=np.arange(len(p))/4
    # Preserve the selected elbow plane for inside/outside, mirroring both roles.
    free=np.flatnonzero(~support(main,s))
    first,last=(free[0]-1)/4+2,(free[-1]+1)/4
    inside=('Left' in main)==(s=='L')
    magnitude=4. if inside else 10.
    if main.endswith('360') and '--initial' not in sys.argv:magnitude+=4.
    amount=magnitude*(1 if s=='L' else -1)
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

def patch(main,out,allowed):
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
        p,r=clearance(p,r,s,main)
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
            assert np.max(np.abs(values(track['input']).ravel()-np.arange(len(book['clips'][main]['root']))/60))<1e-6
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
            assert n==len(moving) and w==4
            output=values(idx,out)
            output[moving]=key[moving]
            for k in np.flatnonzero(moving):allowed[off+16*k:off+16*(k+1)]=True
            assert np.array_equal(output[~moving],original[~moving])
            assert np.max(abs(norm(output)-1))<2e-6
            changed[name]=np.flatnonzero(np.any(original!=output,axis=1)).tolist()
            par=goal
    assert len(changed)==8 and all(changed.values())
    return changed

def build():
    out=bytearray(raw)
    allowed=np.zeros(len(out),bool)
    reference=(home.parents[1]/'qa/HoundWrist02/40-stage/Stand/Hound/Clear.glb').read_bytes()
    assert digest(reference)=='5285e9bdb8ce3dca3bcd57f8358b15a343db3bfc7370d67dec9a3bb8c732dd85'
    changed={'leapLeft180':patch('leapLeft180',out,allowed)}
    assert out==reference, 'Selected left 180 was not reproduced exactly'
    for name in jumps:
        if name not in changed:changed[name]=patch(name,out,allowed)
    diff=np.frombuffer(out,'u1')!=np.frombuffer(raw,'u1')
    assert not (diff&~allowed).any() and not diff[:start].any()
    for a in data['animations']:
        for (node,path),sampler in channels(a):
            if a['name'] in changed and path=='rotation' and node in changed[a['name']]:
                assert np.array_equal(values(sampler['input']),values(sampler['input'],out))
                continue
            for key in ['input','output']:
                index=sampler[key]
                assert np.array_equal(values(index),values(index,out))
    ver='v01' if '--initial' in sys.argv else 'v02'
    for target in [home/ver/'Hound.glb',folder/'Hound.glb']:
        if target.exists() and target.read_bytes()!=out:
            assert target==folder/'Hound.glb' and ver=='v02' and target.read_bytes()==(home/'v01/Hound.glb').read_bytes()
        if not target.exists() or target.read_bytes()!=out:target.write_bytes(out)
        assert target.read_bytes()==out
    info=dict(sha256=digest(out),control=digest(raw),reference=digest(reference),sidecar=digest((folder/'motion.json').read_bytes()),
              changed=changed,modified_bytes=int(diff.sum()),size=len(raw),
              unchanged=[a['name'] for a in data['animations'] if a['name'] not in changed])
    (home/ver/'protection.json').write_text(json.dumps(info,indent=2))
    print('PASS',info['sha256'],info['modified_bytes'],'bytes',len(info['unchanged']),'protected animations',
          {k:len(v) for k,v in changed.items()})
if __name__=='__main__':build()
