"""Independent glTF read, joint, skin and triangle checks in mm."""
import sys,json,time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import rig
from vanes import Tree,case
from export import GLB,sha,dump
from weights import skin_subset

def parts(folder):
    book=json.loads((folder/'model.json').read_text('utf8'))
    stem=book.get('stem','Trident07')
    assert stem in ('Trident07','Trident09','Trident10','Trident11')
    file=folder/(stem+'.glb')
    assert sha(file)==book['sha']
    g=GLB(file)
    xyz,j,weights,f=g.geometry()
    assert g.names==book['joints']
    assert np.abs(weights.sum(1)-1.).max()<2.e-6
    assert len(g.doc['images'])==4
    off=base=0
    pieces={}
    for name,(n,l) in book['parts'].items():
        key=name.replace('Inside','')
        pieces.setdefault(key,[]).append((slice(off,off+n),f[base:base+l]))
        base+=l;off+=n
    data={}
    for key,sub in pieces.items():
        a,b=sub[0][0].start,sub[-1][0].stop
        q=xyz[a:b]*1000.
        p,ids,inv=np.unique(q,axis=0,return_index=True,return_inverse=True)
        assert np.all(j[a:b][ids[inv]]==j[a:b]) and np.allclose(weights[a:b][ids[inv]],weights[a:b])
        tri=inv[np.concatenate([faces for sl,faces in sub])-a]
        data[key]=(p.copy(),tri,j[a:b][ids],weights[a:b][ids])
    return g,book,data

def frames(g,name,t):
    m=g.forward(name,t)@g.bind
    m[:,:,:3,3]*=1000
    return m

def locate(data,m):
    x,f,ids,w=data
    return skin_subset(x,ids,w,m)

def combine(data):
    ids=[];tris=[];poses=[];keys=list(data)
    for n,key in enumerate(keys):
        p,f,j,w=data[key]
        tris.append(f+sum(map(len,poses)))
        poses.append(p)
        ids.extend([n]*len(f))
    return np.vstack(poses),np.vstack(tris),np.array(ids),keys

class Check:
    def __init__(self,root,data):
        p,f,self.ids,self.keys=combine(data)
        self.tree=Tree(root,p,f)
        self.data=data
    def contacts(self,pts):
        hits=self.tree.hits(np.vstack([pts[key] for key in self.keys]))
        assert len(hits)<len(self.tree.rows)
        pairs=np.sort(self.ids[hits[:,:2].astype(int)],axis=1)
        result={}
        for i,j in np.unique(pairs,axis=0):
            k1,k2=self.keys[i],self.keys[j]
            n=(pairs[:,0]==i)&(pairs[:,1]==j)
            xyz=hits[n,4:]
            result[k1+'/'+k2]=[len(xyz),xyz.mean(0).round(2).tolist()]
        return result

def statics(data):
    check={}
    for name,(p,f,j,w) in data.items():
        a,b,c=p[f].transpose(1,0,2)
        area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
        volume=float((a*np.cross(b,c)).sum()/6)
        bad,n=case.topology(p,f)
        h=case.intersections(p,f)
        check[name]=[bad,n,len(h),float(area.min()),volume]
        print(name,len(p),len(f),'topology',bad,n,'self',len(h),'min',round(area.min(),9),'volume',round(volume,4),flush=True)
        if len(h):print('location',p[f[h[0]]].mean((0,1)).round(2))
    return check

def small(root,folder):
    g,book,data=parts(folder)
    report=statics(data)
    test=Check(root,data)
    result={}
    for name,keys in [('Unfurl',[0,22,29,43,59,64,78,82,96,118,144,157,165,175,190,207]),('Guard',[35,58,81,101,135])]:
        mats=frames(g,name,np.array(keys)/60.)
        for frame,m in zip(keys,mats):
            pts={key:locate(val,m) for key,val in data.items()}
            for k,row in test.contacts(pts).items():result.setdefault(k,[]).append([name,frame,*row])
    test.tree.close()
    for k,events in result.items():print(k,len(events),max(events,key=lambda e:e[2]))
    print('timing',time.monotonic()-start,flush=True)

if __name__=='__main__':
    start=time.monotonic()
    small(Path(sys.argv[1]),Path(sys.argv[2]))
