"""Atlas correspondence and a pose-independent exposed fracture on the inside of the blade."""
import ctypes as C
from mineral import *
import sys

def scan(work,triangles,w,view=False):
    data=np.ascontiguousarray(triangles,dtype='d')
    assert data.shape[1:]==(3,3) and np.isfinite(data).all()
    dst=np.empty((w,w,4),'f')
    fn=C.CDLL(str(work/'bin/scan.dll')).scan
    fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_int,C.c_int]
    fn.restype=C.c_int
    overlap=fn(data.ctypes.data,len(data),dst.ctypes.data,w,w,view)
    if overlap:raise ValueError(('overlap' if overlap>0 else 'collapsed',overlap))
    return dst

def atlas(work,uv,n):
    t=np.zeros((*uv.shape[:2],3))
    t[:,:,:2]=uv*[n,-n]+[-.5,n-.5]
    return scan(work,t,n)

def challenge(work):
    tri=np.array([[[1,1,1],[9,1,2],[8,10,3]]],float)
    assert (scan(work,tri,12)[...,0].view('i')>=0).sum()>10
    for bad,reason in [(np.vstack([tri,tri]),'overlap'),(tri*0.,'collapsed')]:
        try:scan(work,bad,12)
        except ValueError as ex:assert ex.args[0][0]==reason
        else:raise ValueError('negative control not detected')

def weights(d):
    return np.column_stack([1-d[:,1]-d[:,2],d[:,1:3]])

def interp(a,b,w):
    return np.einsum('ij,ijk->ik',w,a[b])

def layers(root,work,n):
    with np.load(root/'cage.npz') as data:m=dict(data)
    with np.load(root/'basis.npz') as data:m.update(dict(data))
    with np.load(root/'master.npz') as data:
        uv=data['uv']
        normals=data['n']
        part=data['part']
        offset=data['offset'].sum(-1)[data['f']]
    # Verify both triangulations independently. Never replace a missing match with another chart.
    low=atlas(work,m['uv'],n)
    hi=atlas(work,uv,n)
    i,j=low[:,:,0].view('i'),hi[:,:,0].view('i')
    print(root.name,n,'covered',int((i>=0).sum()),'unmatched',np.count_nonzero((i>=0)!=(j>=0)),flush=True)
    mask=i>=0
    assert np.array_equal(mask,j>=0)
    assert np.array_equal(m['part'][i[mask]],part[j[mask]])
    out=np.zeros((n,n,4),'f')
    out[:,:,2]=1.
    for y in range(0,n,128):
        r=slice(y,y+128)
        a=mask[r]
        t,u=i[r][a],j[r][a]
        x=weights(low[r][a])
        h=weights(hi[r][a])
        N=unit(interp(m['n'],t,x))
        T=unit(interp(m['t'],t,x))
        T=unit(T-N*(T*N).sum(-1,keepdims=True))
        B=np.cross(N,T)*np.sign(interp(m['sign'],t,x))
        H=unit(interp(normals,u,h))
        nz=(H*N).sum(-1)
        assert nz.min()>.15,nz.min()
        out[r][a]=np.column_stack([(H*T).sum(-1),(H*B).sum(-1),nz,(h*offset[u]).sum(1)])
    return m,low,out

def cover(work,m,low):
    # Rays from the closed position mask the warmest exposed flake in the texture.
    # No hidden geometry, per-frame controls, emissive animation or runtime material switch.
    names,_,_,anim=arrays(work/'reference','K01')
    jaw=[names.index('palm.R'),names.index('finger.R')]
    aa=anim['K01_Ambush']
    ii=low[:,:,0].view('i')
    sy,sx=np.where((ii>=0)&np.isin(m['owner'][m['f'][ii,0]],jaw))
    tr=ii[sy,sx]
    b=weights(low[sy,sx])
    mask=np.zeros(ii.shape,'f')
    view=np.zeros((2,len(sx)),'f')
    for num,k in enumerate([0,108]):
        verts=mv(aa['D'][k,m['owner']],m['v'])+aa['P'][k,m['owner']]
        center=verts[np.isin(m['owner'],jaw)].mean(0)
        # 0.45 mm / pixel over the working area.
        for az in range(0,360,15):
            for el in ([44,55,66] if not num else [49,54]):
                a,t=map(math.radians,(az,el))
                c=V(math.sin(a)*math.cos(t),-math.cos(a)*math.cos(t),math.sin(t))
                right=unit(np.cross(Z,c))
                mat=np.array([right*2.15,np.cross(right,c)*2.15,c])
                p=(verts-center)@mat.T+[512,512,0]
                z=scan(work,p[m['f']],1024,True)[:,:,3]
                q=interp(p,m['f'][tr],b)
                x,y=np.rint(q[:,:2]).astype(int).T
                assert min(x.min(),y.min())>=0 and max(x.max(),y.max())<1024
                normal=unit(interp(m['n'],tr,b))
                cos=(mv(aa['D'][k,m['owner'][m['f'][tr,0]]],normal)*c).sum(-1)
                view[num]=np.maximum(view[num],np.where(q[:,2]>z[y,x]-1.,cos,0.))
    mask[sy,sx]=(view[0]<.032)*ramp(.06,.46,view[1])
    radius=max(1,len(mask)//1024)
    disk=cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*radius+1,2*radius+1))
    mask=cv.erode(mask,disk)
    mask=cv.GaussianBlur(mask,(0,0),radius*.52)
    print('Hidden facet',int((mask>.5).sum()),'pixels',flush=True)
    return mask

def prepare(work,root,n):
    challenge(work)
    m,low,out=layers(root,work,n)
    shade_mask=cover(work,m,low) if root.name=='K01' else np.zeros((n,n),'f')
    np.savez(root/('transfer%d.npz'%n),low=low,relief=out,chip=shade_mask)

if __name__=='__main__':
    for root in sys.argv[3:]:
        prepare(Path(sys.argv[1]),Path(root),int(sys.argv[2]))
