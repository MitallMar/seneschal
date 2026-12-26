"""Independent summary for the selected export and the timed, isolated pair."""
import json,sys,struct,hashlib,math
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
work=Path(sys.argv[1])
def read(path):return json.loads(path.read_text(encoding="utf-8-sig"))
def sha(raw):return hashlib.sha256(raw).hexdigest()
def glb(path):
    b=path.read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    return json.loads(b[20:20+n]),b[28+n:]
def view(doc,bin,idx):
    v=doc['bufferViews'][idx]
    start=v.get('byteOffset',0)
    return bin[start:start+v['byteLength']]
def textures(doc,bin):return [sha(view(doc,bin,im["bufferView"])) for im in doc["images"]]
def layout(doc):
    nodes=doc["nodes"]
    return sorted([(nodes[i]["name"],sorted(nodes[j]["name"] for j in nodes[i].get("children",[]))) for i in doc["skins"][0]["joints"]])
def props(path):
    d,b=glb(path)
    return layout(d),textures(d,b)
def delta(p,r):
    a,x=glb(p);b,y=glb(r)
    assert a==b
    diff=[]
    tangents=[a['accessors'][m['attributes']['TANGENT']]['bufferView'] for m in a['meshes'][0]['primitives']]
    for i in range(len(a["bufferViews"])):
        left,right=view(a,x,i),view(b,y,i)
        if left==right:continue
        assert i in tangents,i
        gap=float(abs(np.frombuffer(left,'<f4')-np.frombuffer(right,'<f4')).max())
        assert gap<.0005
        diff.append([i,gap])
    return diff
actual=root/'v02/Flanker.glb'
donor=work/'donor'
cold=work/'cold02/ready'
warm=work/'warm02'
a,x=props(actual);b,y=props(donor/'Hound-M-2k-v08.glb')
assert a==b and len(a)==32 and set(y).issubset(x)
new=read(actual.with_name('motion.json'))["clips"]
old=read(donor/'motion.json')["clips"]
out={'sha256':sha(actual.read_bytes()),'donor_maps':len(y),'bones':len(a),'derived':sorted(set(new)-set(old))}
for k in ['duration','states','contacts','root','events']:
    out[k]=[key for key in old if old[key][k]!=new[key][k]]
assert len(new)==27 and len(old)==25
assert set(out['derived'])=={'flankRight','flankLeft'}
assert not any(out[k] for k in ['states','contacts','duration','events'])
out["measures"]={}
for key in out["derived"]:
    p=new[key]["root"]
    dist=sum(math.hypot(u[1]-v[1],u[2]-v[2]) for u,v in zip(p,p[1:]))
    out["measures"][key]=[dist,math.degrees(p[-1][3]),p[-1][0]]
    assert abs(dist-7.35)<.004 and abs(abs(p[-1][3])-math.pi/2)<1e-5
raw=read(work/'cold02/benchmark.json')
def timing(p):return int((p/'timing.txt').read_text(encoding='utf-8-sig').split()[1])
c=raw['preparation']+timing(cold);w=timing(warm)
assert sha((cold/'Flanker.glb').read_bytes())==sha((warm/'Flanker.glb').read_bytes())
out["timing"]={'cold_ms':c,'warm_ms':w,'percent':100*(1-w/c),'compared_glb':sha((cold/'Flanker.glb').read_bytes())}
out['tangent_difference']=delta(actual,warm/'Flanker.glb')
assert len({sha((p/'motion.json').read_bytes()) for p in (actual.parent,cold,warm)})==1
out["blender_max_mm"]=max(r["slip_mm"][0] for r in read(root/'review/measured-v02.json').values())
(root/'review/reuse.json').write_text(json.dumps(out,indent=2))
print(out["root"],out["measures"],out['tangent_difference'],out['blender_max_mm'])
