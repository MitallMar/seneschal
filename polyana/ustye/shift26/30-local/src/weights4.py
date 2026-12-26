"""Anonymous downloads of the official 4B components. No user files or tokens sent."""
from pathlib import Path
import datetime as dt,time,hashlib,subprocess,sys,json
mine=next(p for p in Path(__file__).resolve().parents if p.name=='30-local')
stage=mine/'lab4'
game='GameAsset-dev/GameAsset-Tex-4B/resolve/9aee3611cb70d55a79745618b7d938d7bd2a9a87/'
files=[
('ultratex',game+'comfyui/empty_pos_4b.pt',15747214,'f3e8d48bd6c6c79b742a5a97c5736f0b6e20ab782d200de7f73cfcef59d40f36'),
('ultratex',game+'vae/gameasset_tex_4b_decoder.pt',99284635,'b9a6e420cad87411d87920d4c6dca223f0ede854124f4d48aabfd0acdf7c43ec'),
('vae','Comfy-Org/Flux-2-Klein-4B/resolve/5b3abca5c0dc1ecd4eaf3340868d09063fc1c965/split_files/vae/flux2-vae.safetensors',336211292,'868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3'),
('loras',game+'comfyui/gameasset_tex_4b_lora_comfy.safetensors',1478523024,'8c1f6c7017d176176474f680b180451754117dcbaea8964bc1516441357c8772'),
('diffusion_models','black-forest-labs/FLUX.2-klein-base-4B/resolve/a3b4f4849157f664bdbc776fd7453c2783562f4d/flux-2-klein-base-4b.safetensors',7751105712,'9c5fed22b76baea749d88fc2abe3ad53245e7b21a0d353a762665eea00043b92')]
def guard():
    if (mine.parent/'00-stage/STOP.md').exists():raise RuntimeError('STOP')
    if dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).replace(tzinfo=None)>=dt.datetime(2026,12,26,22,30):raise RuntimeError('Closed')
    if time.time()-(stage/'start.txt').stat().st_mtime>3370:raise RuntimeError('1h budget')
def fetch(folder,rel,size,expected):
    url='https://huggingface.co/'+rel
    p=stage/'ComfyUI/models'/folder/rel.split('/')[-1]
    p.parent.mkdir(parents=True,exist_ok=True)
    guard()
    t=time.monotonic()
    if not p.exists() or p.stat().st_size<size:
        print('Start',p.name,flush=True)
        args=['curl.exe','-q','--proto','=https','--proto-redir','=https','-sSLf','--max-time','2600','--connect-timeout','20','--speed-limit','4096','--speed-time','60','-C','-','--output',str(p),url]
        proc=subprocess.Popen(args,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            while proc.poll() is None:time.sleep(1);guard()
            if proc.returncode:raise RuntimeError((p.name,proc.returncode))
        finally:
            if proc.poll() is None:proc.terminate();proc.wait()
    assert p.stat().st_size==size
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    assert h==expected,(p.name,h)
    print('Verified',p.name,round(time.monotonic()-t,1),flush=True)
    return dict(name=p.name,url=url,size=size,sha256=h)
if __name__=='__main__':
    data=[fetch(*row) for row in files]
    with (stage/'weights.json').open('x') as out:json.dump(data,out,indent=2)
