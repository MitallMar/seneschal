"""Independent GLB check for Comfy's static one-mesh export, Y up, Z forward."""
from run import np,root,read,put,sha
import struct,json

def vertices(d):
    assert sha(d/'model.glb')==read(d/'generation.json')['model']
    with (d/'model.glb').open('rb') as f:
        assert struct.unpack('<4sII',f.read(12))==(b'glTF',2,(d/'model.glb').stat().st_size)
        n,t=struct.unpack('<I4s',f.read(8))
        assert t==b'JSON'
        j=json.loads(f.read(n))
        assert j['nodes']==[{'mesh':0}]
        primitive,=j['meshes'][0]['primitives']
        acc=j['accessors'][primitive['attributes']['POSITION']]
        view=j['bufferViews'][acc['bufferView']]
        assert acc['type']=='VEC3' and acc['componentType']==5126 and view.get('byteStride',12)==12
        assert j['accessors'][primitive['indices']]['count']==3*read(d/'mesh.json')['triangles']
        n,t=struct.unpack('<I4s',f.read(8))
        assert t==b'BIN\0'
        f.seek(view.get('byteOffset',0)+acc.get('byteOffset',0),1)
        v=np.frombuffer(f.read(12*acc['count']),dtype='<f4').reshape(-1,3)
        assert np.isfinite(v).all()
        return v

def check(i):
    d=root/f'case{i}'
    v=vertices(d)
    m=read(d/'mesh.json')
    x,y,z=v.T
    size=np.ptp(v,axis=0)
    assert np.allclose(size[[0,2,1]],m['extent'],atol=1e-5)
    boxes=read(d/'lock.json')['boxes']
    measured=np.array([[b[2]-b[0],b[3]-b[1]] for b in boxes])
    expected=size[[[0,1],[2,1],[0,1],[2,1]]]*1024/m['ortho']
    error=float(abs(measured-expected).max())
    assert error<3
    report={'max_error_px':round(error,3)}
    if i==5:
        # Frontmost surface in each probe. Positive Z faces the front camera.
        report['shield']={}
        for h in [.30,.04,-.16]:
            values=[float(z[(abs(y-h)<.012)&(abs(x-u)<.009)].max()) for u in [-.24,0,.24]]
            assert values[1]>max(values[0],values[2])
            report['shield'][str(h)]=[round(a,4) for a in values]
    if i==7:
        # A detached-looking second edge can be tested without interpreting shading.
        report['blade']={}
        for h in [-.34,-.37]:
            s=z[(abs(y-h)<.005)&(abs(x)<.03)]
            assert s.min()<-.04 and s.max()>.07 and not np.any(abs(s)<.025)
            report['blade'][str(h)]=[round(float(a),4) for a in (s.min(),s.max())]
    return report
if __name__=='__main__':
    data={str(i):check(i) for i in range(1,8)}
    print(data)
    put(root/'mesh-check.json',data)
