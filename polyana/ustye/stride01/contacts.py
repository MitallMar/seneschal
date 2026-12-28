from receive import *
def solids(r,dst,poses):
    data=dict(heads=r.head)
    for i in range(1,34):
        sel=r.faces[r.owner[r.faces[:,0]]==i]
        assert len(sel)
        pts,f=np.unique(r.v[sel].reshape(-1,3),axis=0,return_inverse=True)
        data['v'+str(i)]=pts
        data['f'+str(i)]=f.reshape(-1,3)
    for name,value in poses.items():data['m'+name]=value[0]
    np.savez(dst/'solids.npz',**data)
    write(dst/'collision.json',dict(parent=r.parent,names=r.names,clips=list(poses)))
if __name__=='__main__':
    w,q=map(Path,sys.argv[1:3])
    for key in sys.argv[3:] or KEYS:
        r=Rig(w,key)
        _,_,_,poses=result(q/'qa',key)
        solids(r,q/key,poses)
