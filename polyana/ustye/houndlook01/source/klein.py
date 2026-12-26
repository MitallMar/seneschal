"""Run offline FLUX.2 Klein jobs on the private loopback instance only."""
from pathlib import Path
import urllib.request as web, urllib.error, json, time,sys,shutil
root=Path(__file__).parent.parent
samples=root/'samples'
server=Path(sys.argv[1])/'server'
port=int(sys.argv[2])
def api(url,body=None):
    req=web.Request(f'http://127.0.0.1:{port}/'+url,headers={'Content-Type':'application/json'},data=None if body is None else json.dumps(body).encode())
    try:
        with web.build_opener(web.ProxyHandler({})).open(req,timeout=25) as fp:return json.load(fp)
    except urllib.error.HTTPError as ex:raise RuntimeError(ex.read().decode()[:900])
def generate(name,task):
    img=samples/(name+'.png')
    if img.exists():raise FileExistsError(img)
    width,height=task['size']
    graph={}
    def node(op,**kw):
        ident=str(len(graph)+1)
        graph[ident]={'class_type':op,'inputs':kw}
        return [ident,0]
    model=node('UNETLoader',unet_name='flux-2-klein-4b-fp8.safetensors',weight_dtype='default')
    clip=node('CLIPLoader',clip_name='qwen_3_4b.safetensors',type='flux2',device='default')
    vae=node('VAELoader',vae_name='flux2-vae.safetensors')
    pos=node('CLIPTextEncode',clip=clip,text=task['prompt'])
    if task.get('image'):
        source=samples/task['image']
        shutil.copyfile(source,server/'input'/source.name)
        ref=node('LoadImage',image=source.name)
        pos=node('ReferenceLatent',conditioning=pos,latent=node('VAEEncode',pixels=ref,vae=vae))
    cfg=node('CFGGuider',model=model,positive=pos,negative=node('ConditioningZeroOut',conditioning=pos),cfg=1.)
    sample=node('SamplerCustomAdvanced',guider=cfg,noise=node('RandomNoise',noise_seed=task['seed']),
                sampler=node('KSamplerSelect',sampler_name='euler'),
                sigmas=node('Flux2Scheduler',steps=4,width=width,height=height),
                latent_image=node('EmptyFlux2LatentImage',width=width,height=height,batch_size=1))
    out=node('SaveImage',images=node('VAEDecode',samples=sample,vae=vae),filename_prefix=name)
    start=time.monotonic()
    key=api('prompt',{'prompt':graph})['prompt_id']
    print('Queued',name,key,flush=True)
    while time.monotonic()-start<600:
        job=api('history/'+key).get(key)
        if not job:time.sleep(1);continue
        if not job['status']['completed'] or job['status']['status_str']!='success':
            raise RuntimeError(str(job['status']['messages'][-1])[:900])
        item=job['outputs'][out[0]]['images'][0]
        assert item['type']=='output' and item['filename'].startswith(name)
        shutil.copyfile(server/'output'/item['subfolder']/item['filename'],img)
        (root/'review'/(name+'.json')).write_text(json.dumps({'seconds':time.monotonic()-start,'workflow':graph},indent=2))
        print('Saved',img.name,round(time.monotonic()-start,1),flush=True)
        return
    raise TimeoutError(key)
jobs=json.loads((Path(__file__).parent/'jobs.json').read_text(encoding="utf-8-sig"))
for name in sys.argv[3:]:generate(name,jobs[name])
