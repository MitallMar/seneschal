"""Validate actual glTF buffers, weights and clip timing before the engine import."""
import struct, math, sys, json, hashlib, pathlib, collections
def read(path):
    raw=path.read_bytes()
    magic,ver,size=struct.unpack_from('<4sII',raw)
    assert magic==b'glTF' and ver==2 and size==len(raw),'bad GLB envelope'
    n,typ=struct.unpack_from('<I4s',raw,12)
    assert typ==b'JSON'
    gl=json.loads(raw[20:20+n])
    size,typ=struct.unpack_from('<I4s',raw,20+n)
    data=memoryview(raw)[28+n:]
    assert typ==b'BIN\0' and size==len(data)
    assert len(gl['buffers'])==1 and 'uri' not in gl['buffers'][0]
    assert all('uri' not in im for im in gl.get('images',[])),'external image'
    def rows(i):
        a=gl['accessors'][i];v=gl['bufferViews'][a['bufferView']]
        off=v.get('byteOffset',0)+a.get('byteOffset',0)
        t={5126:'f',5125:'I',5123:'H',5121:'B',5120:'b',5122:'h'}[a['componentType']]
        num={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        s=struct.Struct('<'+num*t)
        stride=v.get('byteStride',s.size)
        assert off+(a['count']-1)*stride+s.size<=v.get('byteOffset',0)+v['byteLength']<=len(data)
        for k in range(a['count']):
            p=s.unpack_from(data,off+k*stride)
            if a.get('normalized',False):
                divisor={'H':65535,'B':255,'b':127,'h':32767}[t]
                p=tuple(max(-1.,x/divisor) for x in p)
            assert all(math.isfinite(x) for x in p)
            yield p
    out=dict(file=path.name,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),triangles=0,vertices=0,meshes=0,skins=[],clips={},max_weight_error=0,zero_area=0,materials=[m.get('name') for m in gl.get('materials',[])])
    for s in gl.get('skins',[]):
        assert len(set(s['joints']))==len(s['joints'])
        assert len(list(rows(s['inverseBindMatrices'])))==len(s['joints'])
        out['skins'].append(len(s['joints']))
    for node in gl['nodes']:
        if 'mesh' not in node:continue
        out['meshes']+=1
        for p in gl['meshes'][node['mesh']]['primitives']:
            assert p.get('mode',4)==4
            a=p['attributes']
            points=list(rows(a['POSITION']));n=len(points)
            idx=[x[0] for x in rows(p['indices'])] if 'indices' in p else list(range(n))
            assert len(idx)%3==0 and min(idx)>=0 and max(idx)<n
            out['triangles']+=len(idx)//3
            out['vertices']+=n
            for i in range(0,len(idx),3):
                x,y,z=(points[idx[i+j]] for j in range(3))
                u=[a-b for a,b in zip(y,x)];v=[a-b for a,b in zip(z,x)]
                if sum((u[i]*v[i-1]-v[i]*u[i-1])**2 for i in range(3))<1e-22:out['zero_area']+=1
            if 'skin' in node:
                assert all(k in a for k in ['JOINTS_0','WEIGHTS_0','NORMAL'])
                if 'TEXCOORD_0' not in a:
                    assert 'COLOR_0' in a and not gl.get('textures'), 'UV required for textured skins'
                    out['vertex_colour_only']=True
                assert all(gl['accessors'][j]['count']==n for j in a.values())
                active=collections.Counter()
                for w,b in zip(rows(a['WEIGHTS_0']),rows(a['JOINTS_0'])):
                    assert min(w)>=0 and max(b)<out['skins'][node['skin']]
                    assert abs(sum(w)-1)<.001,'skin normalization'
                    out['max_weight_error']=max(out['max_weight_error'],abs(sum(w)-1))
                    active.update(i for x,i in zip(w,b) if x>0)
                if 'TEXCOORD_0' in a:
                    for uv in rows(a['TEXCOORD_0']):assert max(map(abs,uv))<100
    for clip in gl.get('animations',[]):
        times=[]
        for channel in clip['channels']:
            assert channel['target']['node']<len(gl['nodes'])
            sample=clip['samplers'][channel['sampler']]
            t=[a[0] for a in rows(sample['input'])]
            assert all(a<b for a,b in zip(t,t[1:]))
            assert t[0]>=0
            values=list(rows(sample['output']))
            assert values
            times.extend(t)
        out['clips'][clip['name']]=[len(clip['channels']),min(times),max(times)]
    assert out['meshes'] and out['triangles']
    return out
if __name__=='__main__':
    outdir=pathlib.Path(sys.argv[1])
    outdir.mkdir(parents=True,exist_ok=True)
    for filename in sys.argv[2:]:
        src=pathlib.Path(filename)
        info=read(src)
        (outdir/(src.stem+'.json')).write_text(json.dumps(info,indent=2),encoding='utf8')
        print(src.name,info['triangles'],info['skins'],info['clips'],info['zero_area'],info['max_weight_error'])
