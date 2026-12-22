"""One original PNG -> the Pixal branch of Comfy's single-image workflow -> GLB."""
from pathlib import Path
import sys, os, shutil, json, time, subprocess
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from PIL import Image
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'gear01'))
from sheets import tasks,sha
base=Path(os.environ['LOCALAPPDATA'])/'Comfy-Desktop'
template=base/'ComfyUI-Installs/ComfyUI/ComfyUI/.venv/Lib/site-packages/comfyui_workflow_templates_json/templates/3d_pixal3d_trellis2_image_to_model.json'
shared=base/'ComfyUI-Shared'
root=Path('outputs/gear07pixal').resolve()
blender=Path(os.environ['ProgramFiles'])/'Blender Foundation/Blender 5.2/blender.exe'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def put(p,x):
    if p.exists():assert read(p)==x,p
    else:p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def request(endpoint,payload=None):
    url='http://127.0.0.1:8193/'+endpoint
    req=url if payload is None else Request(url,json.dumps(payload).encode(),{'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=60) as f:return json.load(f)
    except HTTPError as e:print(e.read().decode()[:1600]);raise

def graph(i):
    assert sha(template)=='ed0b007ecafa60d090c70fbd2b6532b1d778ad61ac555318a7b053c33d3e0af5'
    j=read(template)
    nodes={n['id']:n for n in j['nodes']}
    links={e[0]:e[1:3] for e in j['links']}
    g={}
    prefix=f'Seneschal/gear07pixal/case{i}'
    override={122:dict(image=prefix+'/concept.png'),94:dict(target_resolution=1024),
        288:dict(value=2048),186:dict(target_face_count=240000),241:dict(resolution=640,smooth_iters=6),
        322:dict(filename_prefix=prefix+'/model'),192:dict(resolution=1024)}
    def visit(k,slot=0):
        n=nodes[k]
        if k in [314,315,318,248]:
            key='on_true' if k==248 else 'on_false'
            return visit(*links[next(a['link'] for a in n['inputs'] if a['name']==key)])
        if str(k) not in g:
            inputs={a:b for a,b in n.get('widgets_values_named',{}).items() if a not in ['upload','fixed','control_after_generate']}
            for a in n['inputs']:
                if a['link'] is not None:inputs[a['name']]=visit(*links[a['link']])
            inputs.update(override.get(k,{}))
            g[str(k)]=dict(class_type=n['type'],inputs=inputs)
        return [str(k),slot]
    visit(322)
    assert '40' not in g and '299' not in g and g['319']['inputs']['unet_name']=='pixal3d_int8_convrot.safetensors'
    assert g['298']['class_type']=='Pixal3DConditioning' and '56' in g
    assert sum(n['class_type']=='LoadImage' for n in g.values())==1
    g['400']=dict(class_type='SaveImage',inputs=dict(images=['312',0],filename_prefix=prefix+'/crop'))
    return g

def prep():
    rows=tasks()
    assert rows==read(Path('outputs/gear07a/items.json'))
    hashes=read(Path('outputs/gear07a-review/inputs.json'))
    for i,r in enumerate(rows,1):
        k=r['id']
        d=root/f'case{i}'
        d.mkdir(exist_ok=True)
        c=shared/'output/Seneschal'/('gear07a_'+k)/'text/text_00001_.png'
        t=Path('outputs/gear07a-review')/d.name/'task.txt'
        assert sha(c)==hashes[k]['concept'] and sha(t)==hashes[k]['task']==sha(Path('outputs/ustye-gear01')/k/'review-v05.txt')
        g=graph(i)
        for src,target in [(c,shared/'input'/g['122']['inputs']['image']),(c,d/'concept.png'),(t,d/'task.txt')]:
            target.parent.mkdir(exist_ok=True,parents=True)
            if not target.exists():shutil.copyfile(src,target)
            assert sha(target)==sha(src)
        put(d/'graph.json',g)
        print(k,sha(c)[:10],len(g),flush=True)

def generate(i):
    d=root/f'case{i}'
    target=shared/'output/Seneschal/gear07pixal'/d.name
    ticket=d/'ticket.txt'
    if not ticket.exists():
        q=request('queue')
        assert not target.exists() and not q['queue_running'] and not q['queue_pending']
        with ticket.open('x') as f:f.write(request('prompt',{'prompt':graph(i)})['prompt_id'])
    pid=ticket.read_text()
    for _ in range(1200):
        h=request('history/'+pid).get(pid)
        if h:break
        time.sleep(1)
    else:raise TimeoutError(pid)
    status=h['status']
    put(d/'status.json',status)
    if status['status_str']!='success':
        raise RuntimeError([v.get('exception_message','')[:350] for k,v in status['messages'] if k=='execution_error'])
    a,b=[v['timestamp'] for k,v in status['messages'] if k in ['execution_start','execution_success']]
    model,=target.glob('model*.glb')
    crop,=target.glob('crop*.png')
    for src,name in [(model,'model.glb'),(crop,'crop.png')]:
        if not (d/name).exists():shutil.copyfile(src,d/name)
        assert sha(src)==sha(d/name)
    put(d/'generation.json',dict(seconds=(b-a)/1000,model=sha(model),source=sha(d/'concept.png'),graph=sha(d/'graph.json')))
    print(i,'generation',(b-a)/1000,flush=True)

def render(i):
    d=root/f'case{i}'
    assert not (d/'job.txt').exists() and not (d/'lock.json').exists()
    assert sha(d/'model.glb')==read(d/'generation.json')['model']
    start=time.monotonic()
    with (d/'render.log').open('w') as f:
        subprocess.run([blender,'-b','--factory-startup','--python-exit-code','1','-P',here/'render.py','--',d],stdout=f,stderr=subprocess.STDOUT,check=True)
    sheet=Image.new('RGB',(2048,2048))
    masks=[]
    for j,key in enumerate('FLBR'):
        im=Image.open(d/(key+'.png')).convert('RGBA')
        assert im.size==(1024,1024)
        masks.append(np.array(im.getchannel('A'))>127)
        sheet.paste(im,(1024*(j%2),1024*(j//2)),im)
    boxes=[Image.fromarray(m).getbbox() for m in masks]
    assert all(min(*b[:2],1024-b[2],1024-b[3])>=10 for b in boxes)
    iou=[float((a&b).sum()/(a|b).sum()) for a,b in zip(masks[:2],[m[:,::-1] for m in masks[2:]])]
    assert min(iou)>.97
    sheet.save(d/'views.png')
    assert not Image.open(d/'views.png').info
    lock=dict(seconds=round(time.monotonic()-start,2),boxes=boxes,iou=iou,image=sha(d/'views.png'),task=sha(d/'task.txt'),renderer=sha(here/'render.py'))
    put(d/'lock.json',lock)
    print(i,lock,flush=True)
if __name__=='__main__':
    prep()
    for arg in sys.argv[1:]:
        i=int(arg)
        if i>0:generate(i)
        render(abs(i))
