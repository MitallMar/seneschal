"""Compare sampled channels by semantic binding and confirm support after import."""
import sys,json,struct,hashlib,csv
from pathlib import Path
def decode(path):
    b=path.read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    scene=json.loads(b[20:20+n])
    data=memoryview(b)[28+n:]
    def value(ix):
        a=scene['accessors'][ix]; v=scene['bufferViews'][a['bufferView']]
        k=v.get('byteOffset',0)+a.get('byteOffset',0)
        assert a['componentType']==5126 and not v.get('byteStride')
        n=4*a['count']*{'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        return hashlib.sha256(data[k:k+n]).digest()
    clips={}
    for c in scene['animations']:
        tracks={}
        for channel in c['channels']:
            t=channel['target']
            sampler=c['samplers'][channel['sampler']]
            key=scene['nodes'][t['node']]['name']+'.'+t['path']
            tracks[key]=(value(sampler['input']),value(sampler['output']),sampler.get('interpolation','LINEAR'))
        clips[c['name'].split('_',1)[1]]=tracks
    return clips
def support(path):
    with path.open(encoding='utf8') as f:
        return {(r['clip'],r['frame60'],r['bone']):(float(r['x']),float(r['y']),float(r['z'])) for r in csv.DictReader(f) if r['id'] in ('F01','F03') and r['clip'] in ('move','brake')}
a,b,x,y,out=map(Path,sys.argv[1:])
one,two=decode(a),decode(b)
result={}
for stage in ['Sidestep','Brake']:
    assert one[stage].keys()==two[stage].keys()
    different=[k for k in one[stage] if one[stage][k]!=two[stage][k]]
    assert all(k.startswith(('palm.R','wrist.R','arm.R','finger.R')) for k in different),different
    result[stage]=dict(total=len(one[stage]),matched=len(one[stage])-len(different),changed=different)
aa,bb=support(x),support(y)
assert aa.keys()==bb.keys() and len(aa)==(181+25)*8
result['tips']=len(aa)
result['max_metres']=max(abs(u-v) for key in aa for u,v in zip(aa[key],bb[key]))
assert result['max_metres']<1e-5
out.write_text(json.dumps(result,indent=2),encoding='utf8')
print(result)
