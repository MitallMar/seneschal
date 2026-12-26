"""Compare actual exported buffers, independent of Blender. Scene object names identify channels."""
from pathlib import Path
import sys,json,hashlib,struct
def read(path):
    raw=Path(path).read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+size])
    def data(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        width=n*{5120:1,5121:1,5122:2,5123:2,5125:4,5126:4}[a['componentType']]
        start=28+size+v.get('byteOffset',0)+a.get('byteOffset',0)
        stride=v.get('byteStride',width)
        if stride==width:return raw[start:start+width*a['count']]
        return b''.join(raw[start+j*stride:start+j*stride+width] for j in range(a['count']))
    def sig(i):return hashlib.sha256(data(i)).hexdigest()
    layers=[]
    for mesh in doc['meshes']:
        for p in mesh['primitives']:
            layers.append(dict(material=doc['materials'][p['material']],indices=sig(p['indices']),attributes={k:sig(v) for k,v in p['attributes'].items()}))
    clips={}
    for anim in doc['animations']:
        tracks={}
        for channel in anim['channels']:
            target=channel['target'];sample=anim['samplers'][channel['sampler']]
            k=doc['nodes'][target['node']]['name']+'/'+target['path']
            tracks[k]=(sig(sample['input']),sig(sample['output']),sample.get('interpolation','LINEAR'))
        clips[anim['name'].split('_',1)[1]]=tracks
    skin=doc['skins'][0]
    return dict(layers=layers,skin_joints=[doc['nodes'][j]['name'] for j in skin['joints']],bind=sig(skin['inverseBindMatrices']),clips=clips)
def compare(a,b):
    l,r=read(a),read(b)
    result={k:l[k]==r[k] for k in ['layers','skin_joints','bind']}
    report={}
    for clip in sorted(l['clips'].keys() & r['clips'].keys()):
        before=l['clips'][clip];after=r['clips'][clip]
        delta=sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
        report[clip]=dict(channels=len(before),different=delta)
    result['common_clips']=report
    result['added']=sorted(r['clips'].keys()-l['clips'].keys())
    result['removed']=sorted(l['clips'].keys()-r['clips'].keys())
    return result
if __name__=='__main__':
    a,b,out=sys.argv[1:]
    result=compare(a,b)
    print(json.dumps(result,indent=2))
    Path(out).write_text(json.dumps(result,indent=2))
