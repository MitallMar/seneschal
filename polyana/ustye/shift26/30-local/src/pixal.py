"""Pixal3D 4-view local queue. Run from repository root with -I -B -X utf8.
The prepare step never starts a server. An approved GPU window is required for run.
"""
from pathlib import Path
import sys,os,datetime as dt,json,hashlib,time,argparse,subprocess,socket,urllib.request,urllib.error,shutil
import numpy as np
from PIL import Image
BASE=Path(__file__).resolve().parent
MINE=next(p for p in BASE.parents if p.name=='30-local')
ROOT=MINE.parent
DESK=Path(os.environ['LOCALAPPDATA'])/'Comfy-Desktop'
CO=DESK/'ComfyUI-Installs/ComfyUI/ComfyUI'
WEIGHTS=DESK/'ComfyUI-Shared/models'
TPL=CO/'.venv/Lib/site-packages/comfyui_workflow_templates_json/templates/3d_pixal3d_multi_views.json'
sys.path.insert(0,str(Path('polyana/comfy/pixal_orc').resolve()))
import workflow
SLOTS=['front','left','back','right']
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def guard():
    if (ROOT/'00-stage/STOP.md').exists() or dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).replace(tzinfo=None)>=dt.datetime(2026,12,26,22,30):raise RuntimeError('Stop new work')
def graph():
    assert sha(TPL)=='b4810926f7c2e0acfa1f13ff97888a257ad1c0990e76f4bd887679268de1d7d0'
    g=workflow.build(TPL,'pbr',3.)[1]
    for k in (193,192,348,351,353,312,349,350,352,340,344,343,346):del g[str(k)]
    for slot,(node,_,name,_) in zip(SLOTS,workflow.VIEWS,strict=True):
        g[str(node)]['inputs']['image']=name
        g['324']['inputs'][slot]=[str(node),0]
    for node,name in [('372','PBR'),('380','Shape')]:g[node]['inputs']['filename_prefix']=name
    assert g['319']['inputs']['unet_name']=='pixal3d_multiview_int8_convrot.safetensors'
    assert len(g)==44 and sum(n['class_type']=='LoadImage' for n in g.values())==4
    for v in g.values():
        for slot in v['inputs'].values():
            if isinstance(slot,list):assert slot[0] in g
    return g
def fields(ims):
    assert len(ims)==4 and len({im.size for im in ims})==1
    w,h=ims[0].size
    assert w==h and w>=512
    boxes=[]
    for im in ims:
        assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),'require full cutout alpha'
        a=np.array(im.getchannel('A'))
        y,x=np.where(a>=128)
        assert 0<min(x.min(),y.min()) and max(x.max(),y.max())<w-1,'clipping'
        boxes.append([int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)])
    b=np.asarray(boxes)
    # Opposed views share a centre reflected about the original optical axis.
    u=(b[:,0]+b[:,2])/2-w/2
    cx=w/2+(u-np.roll(u,2))/2
    cy=(b[:,1].min()+b[:,3].max())/2
    r=max((cx-b[:,0]).max(),(b[:,2]-cx).max(),cy-b[:,1].min(),b[:,3].max()-cy)
    wh=round(2*r*1.1)
    assert wh>0
    out=[]
    for im,x in zip(ims,cx):
        x0,y0=round(x-wh/2),round(cy-wh/2)
        crop=im.crop((x0,y0,x0+wh,y0+wh))
        rgb=Image.new('RGB',crop.size)
        rgb.paste(crop,(0,0),crop)
        out.append((rgb.resize((1024,1024),Image.Resampling.LANCZOS),crop.getchannel('A').resize((1024,1024),Image.Resampling.LANCZOS)))
    return out,dict(size=w,boxes=boxes,cx=cx.tolist(),cy=cy,side=wh,scale=1024/wh)
def prepare(d,src,review):
    guard()
    assert (src/'READY.md').is_file() and review.is_file()
    names=[v[2] for v in workflow.VIEWS]
    paths=[src/n for n in names]
    assert len(set(map(sha,paths)))==4
    ims=[Image.open(p) for p in paths]
    crops,m=fields(ims)
    g=graph()
    d.mkdir(parents=True,exist_ok=False)
    for n in ['input','alpha','output','user','temp','cache','previews']:(d/n).mkdir()
    m.update(sources={str(p.relative_to(ROOT)):sha(p) for p in paths+[src/'READY.md',review]},prepared={},template=sha(TPL))
    for (im,a),name in zip(crops,names):
        im.save(d/'input'/name);a.save(d/'alpha'/name)
        with Image.open(d/'input'/name) as check:assert check.tobytes()==im.tobytes()
        m['prepared'][name]=sha(d/'input'/name)
    save(d/'graph.json',g);m['graph']=sha(d/'graph.json')
    save(d/'inputs.json',m)
    print(json.dumps(m,ensure_ascii=False,indent=2))
def gpu():
    text=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu','--format=csv,noheader,nounits'],text=True)
    return list(map(int,text.strip().split(',')))
def request(port,path,payload=None):
    url='http://127.0.0.1:'+str(port)+'/'+path
    req=urllib.request.Request(url,json.dumps(payload).encode(),{'Content-Type':'application/json'}) if payload else url
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req,timeout=12) as res:return json.load(res)
    except urllib.error.HTTPError as e:raise RuntimeError(e.read().decode()[:2000])
def run(d,review,allow):
    guard()
    if not allow:raise RuntimeError('Need coordinator approval for this window')
    assert review.is_file() and not (d/'ticket.txt').exists() and not list((d/'output').iterdir())
    m=load(d/'inputs.json')
    assert m['graph']==sha(d/'graph.json') and load(d/'graph.json')==graph()
    assert m['sources'][str(review.relative_to(ROOT))]==sha(review)
    for n,h in m['sources'].items():assert (ROOT/n).is_file() and sha(ROOT/n)==h
    for n,h in m['prepared'].items():assert sha(d/'input'/n)==h
    with socket.socket() as test:
        test.bind(('127.0.0.1',0))
        port=test.getsockname()[1]
    before=gpu()
    if before[1]<12300 or before[2]>30:raise RuntimeError(('GPU busy',before))
    started=time.monotonic()
    env=os.environ.copy()
    for k in ['TEMP','TMP','TMPDIR']:env[k]=str(d/'temp')
    for k in ['TORCH_HOME','TORCHINDUCTOR_CACHE_DIR','HF_HOME','TRITON_CACHE_DIR','CUDA_CACHE_PATH','MPLCONFIGDIR','XDG_CACHE_HOME','NUMBA_CACHE_DIR','PYTHONPYCACHEPREFIX']:env[k]=str(d/'cache'/k)
    env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
    args=[sys.executable,'-B','-X','utf8',str(CO/'main.py'),'--base-directory',str(d),'--models-directory',str(WEIGHTS),'--input-directory',str(d/'input'),'--output-directory',str(d/'output'),'--user-directory',str(d/'user'),'--temp-directory',str(d/'temp'),'--previews-directory',str(d/'previews'),'--port',str(port),'--listen','127.0.0.1','--offline','--cache-none','--disable-partner-nodes','--disable-all-custom-nodes','--disable-auto-launch']
    trace=[]
    with (d/'server.log').open('xb') as log:
        proc=subprocess.Popen(args,cwd=d,stdout=log,stderr=subprocess.STDOUT,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            print('Local server',proc.pid,port,flush=True)
            for _ in range(120):
                if proc.poll() is not None:raise RuntimeError('Comfy startup, see server.log')
                try:q=request(port,'queue');break
                except (urllib.error.URLError,TimeoutError):time.sleep(1)
            else:raise TimeoutError('No server')
            assert not q['queue_running'] and not q['queue_pending']
            guard()
            with (d/'ticket.txt').open('x') as out:
                pid=request(port,'prompt',{'prompt':load(d/'graph.json')})['prompt_id']
                out.write(pid)
            print('Submitted',flush=True)
            for i in range(720):
                if proc.poll() is not None:raise RuntimeError('Server exited, see server.log')
                if (ROOT/'00-stage/STOP.md').is_file():
                    request(port,'interrupt',{'prompt_id':pid})
                    raise RuntimeError('STOP')
                h=request(port,'history/'+pid).get(pid)
                trace.append([round(time.monotonic()-started,1),*gpu()])
                if h:break
                time.sleep(1)
            else:raise TimeoutError('Missing result')
            s=h['status']
            if s['status_str']!='success' or not s['completed']:raise RuntimeError(str(s)[-1500:])
            a,b=[msg['timestamp'] for event,msg in s['messages'] if event in ('execution_start','execution_success')]
            files={}
            for key in ('372','380'):
                item=h['outputs'][key]['3d'][0]
                p=(d/'output'/item['subfolder']/item['filename']).resolve()
                assert p.is_relative_to(d/'output') and p.stat().st_size>10000
                files[key]={'file':str(p.relative_to(d)),'sha256':sha(p),'bytes':p.stat().st_size}
            result=dict(seconds=(b-a)/1000,total=round(time.monotonic()-started,2),files=files,gpu_before=before,gpu_peak_MiB=max(row[1] for row in trace))
            save(d/'result.json',result)
            print(result,flush=True)
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=30)
            save(d/'gpu.json',trace)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=['prepare','run'])
    ap.add_argument('code',choices=['F01','F02','F03','F04'])
    ap.add_argument('art',choices=['v01','v02','v03','v04','v05'])
    ap.add_argument('version',choices=['v01','v02','v03','v04'])
    ap.add_argument('--approved-window',action='store_true')
    a=ap.parse_args()
    src=ROOT/'10-art/ready'/a.code/'виды'/a.art
    review=ROOT/'90-review'/a.code/('виды-'+a.art+'.md')
    d=MINE/'work'/a.code/a.version
    if a.action=='prepare':prepare(d,src,review)
    else:run(d,review,a.approved_window)
