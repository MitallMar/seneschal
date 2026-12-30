"""Only read the locked GLB. Triangle centres and arc length in the bottom UV chart."""
import numpy as np, struct,json,hashlib
from pathlib import Path
from scipy.ndimage import distance_transform_edt
def read(p):
    data=p.read_bytes()
    assert data[:4]==b'glTF' and len(data)==struct.unpack_from('<I',data,8)[0]
    j=struct.unpack_from('<I',data,12)[0]
    return json.loads(data[20:20+j]),data[j+28:]
def view(g,b,i):
    v=g['bufferViews'][i]
    a=v.get('byteOffset',0)
    return b[a:a+v['byteLength']]
def vals(g,b,i):
    ac=g['accessors'][i]
    t={5126:'<f',5123:'<u2'}[ac['componentType']]
    x=np.frombuffer(view(g,b,ac['bufferView']),dtype=t)
    return x.reshape(ac['count'],-1)
def sole(w,rows,cols):
    path=w.parent/'Valve01/Test01/Spitter.glb'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='02564fc5ce7a2c471cab40091e0466fc77cb976692f097d8ae3987da7c7f2495'
    g,b=read(path)
    p=next(x for x in g['meshes'] if x['name']=='Body')['primitives'][0]
    get=lambda name:vals(g,b,p['attributes'][name])
    ix=vals(g,b,p['indices']).reshape(-1,3)
    uv=get('TEXCOORD_0')*[2048.,-2048.]+[-9.5,2038.5]
    to_xyz=lambda a:a[:,[0,2,1]]*[1,-1,1]
    vs=np.column_stack([to_xyz(get('POSITION')),to_xyz(get('NORMAL'))])
    valid=(uv[ix,0].max(axis=1)<cols)&(uv[ix,1].min(axis=1)<rows)
    out=np.full((rows,cols,6),np.nan,dtype='f')
    for f in ix[valid]:
        xy=uv[f]
        (x0,y0),(x1,y1)=np.ceil(xy.min(0)).astype(int),np.floor(xy.max(0)).astype(int)
        x0,y0=max(x0,0),max(y0,0)
        x1,y1=min(x1,cols-1),min(y1,rows-1)
        if x1<x0 or y1<y0:continue
        y,x=np.mgrid[y0:y1+1,x0:x1+1]
        m=np.linalg.inv(np.column_stack((xy,np.ones(3))))
        w0=x*m[0,0]+y*m[1,0]+m[2,0]
        w1=x*m[0,1]+y*m[1,1]+m[2,1]
        w2=1-w0-w1
        mask=(w0>=-1e-5)&(w1>=-1e-5)&(w2>=-1e-5)
        bary=np.column_stack([w0[mask],w1[mask],w2[mask]])
        out[y[mask],x[mask]]=bary@vs[f]
    miss=np.isnan(out[:,:,0])
    assert not miss[24:].any()
    iy,ix=distance_transform_edt(miss,return_distances=False,return_indices=True)
    return out[iy,ix].transpose(2,0,1)
