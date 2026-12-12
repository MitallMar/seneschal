import requests,hashlib,shutil,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
url='https://huggingface.co/IAHispano/Applio'
r=requests.get('https://huggingface.co/api/models/IAHispano/Applio?blobs=true',timeout=40);r.raise_for_status()
j=r.json()
files={f['rfilename']:f for f in j['siblings']}
pairs={'pretrained_v2/f0D40k.pth':'pretraineds/hifi-gan','pretrained_v2/f0G40k.pth':'pretraineds/hifi-gan','predictors/rmvpe.pt':'predictors','embedders/contentvec/config.json':'embedders/contentvec','embedders/contentvec/pytorch_model.bin':'embedders/contentvec'}
def fetch(k):
 key='Resources/'+k
 f=files[key];print(key,f.get('size'),flush=True)
 p=Path('rvc/models')/pairs[k]/Path(k).name;p.parent.mkdir(parents=True,exist_ok=True)
 def sha(x):
  with x.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
 tmp=p.with_suffix(p.suffix+'.part')
 old=Path('../Anna_Voice/models')/('rmvpe' if 'rmvpe' in k else 'hubert')/p.name
 if old.exists() and sha(old)==f.get('lfs',{}).get('sha256'):shutil.copyfile(old,tmp)
 else:
  with requests.get(url+'/resolve/'+j['sha']+'/'+key,stream=True,timeout=90) as s:
   s.raise_for_status()
   with tmp.open('wb') as h:
    for b in s.iter_content(1024*1024):h.write(b)
 assert tmp.stat().st_size==f['size']
 if 'lfs' in f:assert sha(tmp)==f['lfs']['sha256']
 else:assert hashlib.sha1(b'blob '+str(f['size']).encode()+b'\0'+tmp.read_bytes()).hexdigest()==f['blobId']
 tmp.replace(p);print('verified',p,flush=True)
 return [str(p),sha(p)]
with ThreadPoolExecutor(3) as pool:
 Path('anna_weights.json').write_text(json.dumps(dict(revision=j['sha'],files=dict(pool.map(fetch,pairs))),indent=2))
