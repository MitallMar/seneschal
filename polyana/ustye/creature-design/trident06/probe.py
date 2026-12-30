"""Sample the unrigged sheet used in the inspector. No watertightness claims."""
import sys, subprocess, json, struct, hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'workshop/kinematics/volumes'))
from surface import Tree

def parts(file):
    b=file.read_bytes()
    assert hashlib.sha256(b).hexdigest()=='d1a65a1b197767504b830f4cc0488603bed120fce62ab184a88a33437b9c5ffa'
    n=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+n])
    def data(i,fmt):
        a=doc['accessors'][i]
        j=28+n+doc['bufferViews'][a['bufferView']]['byteOffset']
        return np.frombuffer(b,dtype=fmt,count=a['count']*(3 if fmt=='<f4' else 1),offset=j).reshape(-1,3)
    for m in doc['meshes'][:4]:
        a=m['primitives'][0]
        x=data(a['attributes']['POSITION'],'<f4').astype(float)*1000
        f=data(a['indices'],'<u4')
        f=f[x[f][:,:,0].max(axis=1)>0.001]
        p,t=np.unique(f,return_inverse=True)
        yield m['name'],x[p],t.reshape(-1,3)

def sample(length,n):
    code="""
    const f=require('./fan.cjs'),d=f.design(+process.argv[1]),n=+process.argv[2];
    let b=Buffer.from(JSON.stringify({f:d.f,rows:d.rows,cols:d.cols,span:d.span})+'\\n');
    process.stdout.write(b);
    for(let i=0;i<=n;i++){
      const s=f.sample(d,i/n);
      process.stdout.write(Buffer.from(new Float32Array([s.lid,...s.p]).buffer));
    }"""
    data=subprocess.check_output(['node','-e',code,str(length),str(n)],cwd=HERE)
    first,raw=data.split(b'\n',1)
    d=json.loads(first)
    a=np.frombuffer(raw,'<f4').reshape(n+1,-1)
    x=a[:,1:].astype(float).reshape(n+1,-1,3)
    f=np.array(d['f']).reshape(-1,3)
    f=f[((f%(d['rows']+1))==0).sum(axis=1)<2]
    rays=x.reshape(n+1,d['cols'],d['rows']+1,3)[:,d['span']//2::d['span']]
    dist=np.linalg.norm(np.diff(rays,axis=2),axis=-1).sum(axis=2)
    return x,f,a[:,0],dict(veins=dist[0].round(3).tolist(),drift=float(np.ptp(dist,axis=0).max()),midline=float(x[:,:,0].min()),
                            width=float(2*x[:,:,0].max()),tips=rays[0,:,-1].round(2).tolist())

def check(src,root,length,n):
    x,f,angle,report=sample(length,n)
    start=len(x[0])
    faces=[f];names=['Fan'];labels=[np.zeros(len(f),int)];fixed=[]
    for name,p,t in parts(src):
        z=p[:,2]
        u=np.clip((15-z)/235,0,1)
        z-=(length-308)*u*u*(3-2*u)
        if 'Deck' in name:
            t=t[(p[t][:,:,1].max(1)>x[:,:,1].min()-1)&(p[t][:,:,2].min(1)<x[:,:,2].max()+1)]
        labels.append(np.full(len(t),1+int(name.startswith('Lid'))))
        faces.append(t+start);start+=len(p)
        fixed.append(p)
    names+=['Deck','Lid']
    ids=np.concatenate(labels)
    deck=np.vstack(fixed[:2])
    lid=np.vstack(fixed[2:])
    pivot=np.array([20,124,111])
    def xyz(i,ang):
        q=np.clip((ang-3.)/20.,0.,1.)
        s=q*q*(3-2*q)
        r=Rotation.from_euler('XYZ',[ang,-12*s,24*s],degrees=True).as_matrix()
        return np.vstack([x[i],deck,(lid-pivot)@r.T+pivot+np.array([4,7,-10])*s])
    tree=Tree(root,xyz(round(n*.30),angle[round(n*.30)]),np.vstack(faces))
    def probe(i,ang):
        h=tree.hits(xyz(i,ang))
        assert len(h)<len(tree.rows)
        labs=np.sort(ids[h[:,:2].astype(int)],axis=1)
        result={}
        for j,key in enumerate(names):
            h0=h[(labs[:,0]==0)&(labs[:,1]==j)]
            if len(h0):
                result[key]=[len(h0),h0[:,-3:].mean(0).round(2).tolist()]
        h0=h[(labs[:,0]==1)&(labs[:,1]==2)]
        if len(h0):result['case']=[len(h0),h0[:,-3:].mean(0).round(2).tolist()]
        return result
    bad=probe(round(n*.4),0)
    failures={}
    for i,a in enumerate(angle):
        for k,r in probe(i,a).items():failures.setdefault(k,[]).append([i,*r])
    tree.close()
    report.update(samples=n+1,fault=bad,failures={k:[len(v),v[0],max(v,key=lambda e:e[1]),v[-1]] for k,v in failures.items()})
    return report

if __name__=='__main__':
    src,root=map(Path,sys.argv[1:3])
    for length in (308,368):
        r=check(src,root,length,int(sys.argv[3]))
        print(length,json.dumps(r),flush=True)
