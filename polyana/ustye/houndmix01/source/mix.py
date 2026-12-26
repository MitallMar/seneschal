"""One atlas, original geometry. Cyrillic В = C, Д = E, Б = B in the study."""
from pathlib import Path
import cv2 as cv,numpy as np,sys,json,struct,hashlib,shutil
work,out=map(Path,sys.argv[1:3])
art=work/'original'
look=art/'HoundLook01'
sys.path.insert(0,str(look/'source'))
import pack
cv.setNumThreads(2)
src=art/'Hound01/30-surface/v05'
paths={'O':src/'Hound-M-2k-v08.glb','C':look/'looks/v04/C/Hound_C.glb',
       'B':look/'looks/v04/B/Hound_B.glb','E':look/'looks/fix01/E/Hound_E.glb'}
out.mkdir(parents=True,exist_ok=False)
proof=json.loads((look/'source/verified.json').read_text())
for k,p in paths.items():assert pack.sha(p.read_bytes())==proof['labels'][k]['glb']
assert pack.sha((src/'bake/model.bin').read_bytes())==proof['inputs']['30-surface/v05/bake/model.bin']
models={k:pack.read(p) for k,p in paths.items()}
info,buf=models['O']
off=info['bufferViews'][-3]['byteOffset']
for j,data in models.values():
    assert pack.normalised(j)==pack.normalised(info) and buf[:off]==data[:off]
r=np.memmap(work/'atlas0.f32',dtype='float32',mode='r',shape=(2048,2048,15))
valid=r[:,:,13]>=0
x,y,z,nx,ny,nz,u,v,S,T,L,W,K,mat,part=r[valid].T
def ramp(a,b,t):
    t=np.clip((t-a)/(b-a),0,1)
    return t*t*(3-2*t)
def patch(cy,cz,ry,rz):
    return np.exp(-((y-cy)/ry)**2-((z-cz)/rz)**2)
plate=part==8
assert np.isin(mat[plate],[10,11,12]).all() and plate.sum()==527539
skin=(mat==0)&np.isin(part,[0,5])
cheek=patch(.789,.752,.083,.061)
neck=patch(.655,.762,.127,.121)
temple=patch(.811,.864,.079,.049)
eye=patch(.867,.803,.047,.03)
gold=skin*ramp(.47,.625,y)*ramp(.953,.872,y)*ramp(.13,.75,np.abs(nx))
gold*=np.maximum.reduce([.56*cheek,.26*neck,.24*temple])*(1.-ramp(.18,.75,eye))
assert not gold[plate].any() and np.max(gold)<.57
_,nearest=cv.distanceTransformWithLabels((~valid).astype('uint8'),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
nearest-=1
assert np.array_equal(nearest[valid],np.arange(len(gold)))
masks=np.stack((plate.astype('f'),gold,1.-gold-plate),axis=1)
assert np.allclose(masks.sum(1),1) and np.min(masks)>=0
report=dict(protected=off,protected_sha256=pack.sha(buf[:off]),covered=int(valid.sum()),plate=int(plate.sum()),accent_max=float(gold.max()),maps={})
binary=buf[:off]
j=json.loads(json.dumps(info))
for i,key in enumerate(['albedo','normal','orm']):
    def sample(k):return cv.imdecode(np.frombuffer(pack.picture(*models[k],i),np.uint8),-1)[:,:,::-1]
    c=sample('C');b=sample('B');e=sample('E')
    changed=gold>0
    painted=c[valid].copy()
    blend=gold[changed,None]
    q=c[valid][changed].astype('f')*(1-blend)+b[valid][changed]*blend
    if key=='normal':
        n=q/127.5-1
        q=(n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6)+1)*127.5
    painted[changed]=np.rint(q).clip(0,255).astype('uint8')
    painted[plate]=e[valid][plate]
    final=painted[nearest]
    assert np.array_equal(final[valid][plate],e[valid][plate])
    assert np.array_equal(final[valid][~(plate|changed)],c[valid][~(plate|changed)])
    if key=='orm':assert np.array_equal(final[valid][:,[0,2]],c[valid][:,[0,2]])
    f=out/(key+'.png')
    assert cv.imwrite(str(f),final[:,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,5])
    png=f.read_bytes()
    j['bufferViews'][i-3].update(byteOffset=len(binary),byteLength=len(png))
    binary+=pack.pad(png)
    pixels=np.any(painted!=c[valid],axis=1)
    report['maps'][key]={'plate_changed':int(np.sum(plate&pixels)),'face_changed':int(np.sum(changed&pixels)),'sha256':pack.sha(png)}
    assert (plate&pixels).any() and (changed&pixels).any()
j['buffers'][0]['byteLength']=len(binary)
header=pack.pad(json.dumps(j,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),b' ')
file=out/'Hound_Mix.glb'
file.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(binary),len(header),b'JSON')+header+struct.pack('<I4s',len(binary),b'BIN\0')+binary)
result,chunk=pack.read(file)
assert result==j and pack.normalised(result)==pack.normalised(info) and chunk==binary and chunk[:off]==buf[:off]
for idx,name in enumerate(report['maps']):assert pack.sha(pack.picture(result,chunk,idx))==report['maps'][name]['sha256']
shutil.copyfile(art/'Hound01/20-motion/v08/H/motion.json',out/'motion.json')
assert pack.sha((out/'motion.json').read_bytes())==proof['inputs']['20-motion/v08/H/motion.json']
report['glb']=pack.sha(file.read_bytes())
(out/'checks.json').write_text(json.dumps(report,indent=2))
print('PASS',report['glb'][:12],report['plate'],report['maps']['albedo']['face_changed'],report['protected'])
