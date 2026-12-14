"""Run once in each corresponding voice environment. No downloads or synthesis."""
from pathlib import Path
import sys,hashlib,os,json
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
base=Path('C:/Polyana/00/03_Codex')
env=Path(sys.prefix)
root=env.parent
if root not in (base/'Anna_Voice',base/'Anna_Applio') or env!=root/'env' or env.resolve()!=env:raise RuntimeError('Unexpected environment')
print(root)
def check(path,h):
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=h:raise RuntimeError(str(path))
import torch,torchaudio,numpy,soundfile
torch.set_num_threads(3)
print(torch.__version__,torchaudio.__version__,numpy.__version__,soundfile.__version__)
if root.name=='Anna_Voice':
    import safetensors
    rows=(root/'Voice_SHA256.txt').read_text(encoding='utf-8-sig').splitlines()
    for r in rows:
        digest,name=r.split(None,1)
        check(root/name,digest)
    print('Voice checksums',len(rows))
else:
    import faiss
    weights=json.loads((root/'anna_weights.json').read_text())['files']
    for name,h in weights.items():check(root/name,h)
    print('Applio checksums',len(weights))
    for name,h in json.loads((root/'Anna01/checksums.json').read_text()).items():
        p=root/'logs/Anna01'/name
        check(p,h)
        if p.suffix=='.pth':
            d=torch.load(p,map_location='cpu',weights_only=True)
            assert d['step']==58*d['epoch'] and all(torch.isfinite(y).all() for y in d['weight'].values())
            print(name,len(d['weight']),d['step'])
        else:
            index=faiss.read_index(str(p))
            assert index.ntotal>0
            print(name,index.ntotal)
    wav=root/'Anna01/softness/both.wav'
    check(wav,'b4fa69fe867ccdaafef0dccff1e1267ea0187cf1dc376e31fc8608918aeb57fe')
    samples,rate=soundfile.read(wav)
    assert numpy.isfinite(samples).all() and len(samples)>0
    print('WAV',rate,len(samples))
print('OK')
