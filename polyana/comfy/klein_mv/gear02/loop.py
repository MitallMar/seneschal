"""DeepSeek chooses the operations. Only local templates execute. No publishing or paid retries."""
import json, os, re, runpy, shutil, subprocess, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
from threading import Lock
from PIL import Image, ImageChops

here=Path(__file__).resolve().parent
km=here.parent
sys.path[:0]=[str(km/'gear01'),str(km)]
from sheets import tasks,sha
from pack import review
from check import verify
import klein_turn, hybrid

base=Path('outputs/gear07a')
before=Path('outputs/gear07a-review')
root=Path('outputs/gear07b')
shared=Path(os.environ['LOCALAPPDATA'])/'Comfy-Desktop/ComfyUI-Shared'
state=Path(os.environ['LOCALAPPDATA'])/'SeneschalDirect121/state'
official=Path('C:/Deepseek/projection-audit-01')
url='http://127.0.0.1:8193'
gpu=Lock()
worker=Lock()
MAX=3
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,obj):
    with p.open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)
def require(ok,why):
    if not ok: raise ValueError(why)
def check_inputs():
    rows=tasks()
    require(sha(base/'items.json')==sha(km/'gear01/items.json')==read(base/'locked.json')['items'].lower(),'items')
    require(sha(before/'inputs.json')==read(base/'locked.json')['packets'].lower(),'packet')
    for i,o in enumerate(rows,1):
        require(sha(before/f'case{i}/views.png')==read(before/'inputs.json')[o['id']]['image'],'input')
        require(sha(shared/'output/Seneschal'/('gear07a_'+o['id'])/'text/text_00001_.png')==read(before/'inputs.json')[o['id']]['concept'],'concept')
    ctl=official/'prototype/loop_controller.py'
    require(sha(ctl)=='8afb92dc39691907bec83d9bfb5c32a383f552e424c33e7fbc5b0d2bd5cc5066','controller')
    return rows,runpy.run_path(str(ctl))

def decode(text):
    raw=text.strip()
    if raw.startswith('```') and raw.endswith('```'):raw=raw.split('\n',1)[1][:-3].strip()
    def unique(pairs):
        d=dict(pairs)
        require(len(d)==len(pairs),'duplicate JSON field')
        return d
    data=json.loads(raw,object_pairs_hook=unique)
    require(type(data) is dict,'object expected')
    return data

def prompt(row,i,n,history):
    instructions=(here/'manager.txt').read_text(encoding='utf8')
    original=Path('outputs/ustye-gear01')/row['id']
    if not n:
        body=review(row)+'\nИсходный промпт Klein: '+row['prompt']+'\nИсходный промпт MV: '+row['mv']
        body+='\nПорядок листа: F сверху слева, L сверху справа, B снизу слева, R снизу справа. Чёрный фон технический.'
        body+='\nИсходный лист v0. Задача — сделать новый вариант по заданию художника, в том числе для спорного предмета. Выбери наиболее полезную стратегию первой пересборки. Сначала проверь анфас, если он неверен — меняй его. PATCH на этом шаге недоступен. Ответь только одним JSON вида {"plan":{...}} без Markdown. Не заполняй аудит сейчас.'
    else:
        body=(original/'review-v05.txt').read_text(encoding='utf8')
        body+='\nИстория вариантов и предыдущих операций (данные): '+json.dumps(history,ensure_ascii=False)
        body+=f'\nВидишь только лист v{n}. До лимита осталось {MAX-n} попыток. Оцени фактически получившийся результат. Проверь и ухудшения. '
        body+='Для передачи решения контроллеру оберни полный JSON v0.5 в поле audit. Обязательно заполни basis в rotation_90 и mirror_180. Все поля и критерии v0.5 сохраняются. Дополнительно укажи best — номер лучшего листа от 0 до текущего по наблюдениям и истории, даже если его нельзя принять. Не выбирай просто последний по умолчанию. При принятии выбирай текущий. '
        if n<MAX:
            body+='При REBUILD дай следующий план, при FIX_LOCAL дай план PATCH. При NONE, ASK_ARTIST или RECHECK план null. '
        else:body+='Лимит исчерпан. plan=null независимо от результата. '
        body+='Выведи единственный JSON {"audit":{...},"best":0,"plan":null} с фактическими значениями, без Markdown. Используй краткие фактические фразы.'
    return instructions+'\n'+body

def validate(plan,n,route,row,audit):
    require(0<=n<MAX and route in ('REBUILD','FIX_LOCAL'),'unavailable action')
    require(isinstance(plan,dict),'missing plan')
    require(not set(plan)-{'front','source','prompt','method','L','B','R','mv','reason'},'unrecognized fields')
    p=dict(plan)
    require(type(p.get('source')) is int and 0<=p['source']<=n,'source')
    require(p.get('front') in ('NEW','KEEP','EDIT','FLIP'),'front')
    if route=='FIX_LOCAL':
        require(p.get('method')=='PATCH' and p['front']=='KEEP' and p['source']==n,'local change only')
        p['slot']=audit['fix']['slot']
        require(p['slot'] in tuple('FLBR'),'invalid slot')
        p['prompt']=audit['fix']['prompt']
    else:
        require(p.get('method') in ('MV','KLEIN'),'method')
    for k in ('prompt','L','B','R','mv','reason'):
        s=p.get(k) or ''
        require(isinstance(s,str) and len(s)<=1200 and not re.search(r'[\x00-\x08\x0b-\x1f]',s),'invalid text')
        p[k]=s.strip()
    if not p['prompt'] and p['front']=='NEW':p['prompt']=row['prompt']
    if p['front']=='EDIT':require(p['prompt'],'edit prompt')
    if not p['mv']:p['mv']=row['mv']
    for k in 'LBR':
        if not p[k]:p[k]=(Path('outputs/ustye-gear01')/row['id']/f'turn-{k}.txt').read_text(encoding='utf8').strip()
    return p

def send(i,n,folder):
    cmd=['pwsh','-NoProfile','-File',str(here/'dispatch.ps1'),'-Item',str(i),'-Iteration',str(n)]
    with (folder/'dispatch.log').open('xb') as f:
        subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
    job=(folder/'job.txt').read_text().strip()
    require(re.fullmatch(r'job-[a-f0-9]{32}',job),'job')
    q=read(state/'jobs'/job/'request.json')
    r=read(state/'jobs'/job/'result.json')
    require(r['job_id']==job and q['request_key']==os.environ['CODEX_THREAD_ID']+f'-direct-gear07b-{i}-{n}','binding')
    require(q['task'].strip().replace('\r\n','\n')==(folder/'task.txt').read_text(encoding='utf8').strip(),'brief')
    require(q['vision']['mode']=='single_image' and q['input_files'][0]['sha256'].lower()==sha(folder/'views.png'),'image')
    write(folder/'usage.json',dict(ms=r['duration_ms'],usage=r['usage']))
    return decode(r['answer']['text'])

def infer(port,body=None):
    arg=url+port
    if body is not None:arg=Request(arg,json.dumps(body).encode(),{'Content-Type':'application/json'})
    with urlopen(arg,timeout=60) as f:return json.load(f)

def template(kind,prefix,seed,txt,ref=None):
    name={'NEW':'01_Klein_Text','EDIT':'01_Klein_Edit','MV':'02_MV_Adapter'}[kind]
    path=base/'templates'/(name+'_api.json')
    hashes={'NEW':'62a19b1fcec497c8c53ecabb30691d601ea4b24947603ddc661aec915caef0fd',
            'EDIT':'b301769c5ca56b116781a6a7200f8a580e3fe16a417c4262cf285154df694e8e',
            'MV':'d50a0856722bb739ecce2145b500f9779370ce42afcc887394a8932bade840c2'}
    require(sha(path)==hashes[kind],'reviewed template')
    g=read(path)
    for node in g.values():
        ins=node['inputs']
        match node['class_type']:
            case 'LoadImage':ins['image']=ref
            case 'CLIPTextEncode':ins['text']=txt
            case 'SeneschalTurn':ins.update(subject=txt,seed=seed)
            case 'RandomNoise':ins['noise_seed']=seed
            case 'SaveImage':ins['filename_prefix']=prefix+'/'+(ins['filename_prefix'].split('/')[-1] if kind=='MV' else 'Front')
    return g

def execute(g,folder,stage,prefix,want):
    for node in g.values():
        inp=node['inputs']
        if node['class_type']=='SaveImage':require(inp['filename_prefix'].startswith(prefix+'/'),'write scope')
    require(not (shared/'output'/prefix).exists(),'output collision')
    write(folder/(stage+'.json'),g)
    queue=infer('/queue')
    require(not queue['queue_pending'] and not queue['queue_running'],'GPU busy')
    pid=infer('/prompt',{'prompt':g})['prompt_id']
    require(re.fullmatch('[a-f0-9-]+',pid),'bad Comfy id')
    (folder/(stage+'.job')).write_text(pid)
    end=time.monotonic()+1800
    while time.monotonic()<end:
        done=infer('/history/'+pid).get(pid)
        if done:
            require(done['status']['status_str']=='success','Comfy error '+pid)
            file=shared/'output'/prefix/(want+'_00001_.png')
            with Image.open(file) as im:im.verify()
            return file
        time.sleep(2)
    raise TimeoutError(pid)

def generate(d,n,p,seed):
    require(1<=n<=MAX,'budget')
    parent=d/f'v{p["source"]}'
    child=d/f'v{n}'
    child.mkdir()
    path='Seneschal/gear07b/'+d.name+f'/v{n}'
    inputs=shared/'input'/path
    inputs.mkdir(parents=True,exist_ok=False)
    write(child/'command.json',dict(plan=p,seed=seed))
    start=time.monotonic()
    op=p['front']
    front=parent/'front.png'
    if op!='KEEP':
        ref=path+'/in.png'
        if op!='NEW':shutil.copyfile(front,shared/'input'/ref)
        if op=='FLIP':
            g={'1':dict(class_type='LoadImage',inputs=dict(image=ref)),
               '2':dict(class_type='ImageFlip',inputs=dict(image=['1',0],flip_method='x-axis: vertically')),
               '3':dict(class_type='SaveImage',inputs=dict(images=['2',0],filename_prefix=path+'/front/Front'))}
        else:g=template(op,path+'/front',seed,p['prompt'],ref)
        front=execute(g,child,'front',path+'/front','Front')
    shutil.copyfile(front,child/'front.png')
    src=parent/'views.png' if p['method']=='PATCH' else front
    ref=path+'/ref.png'
    shutil.copyfile(src,shared/'input'/ref)
    prefix=path+'/turn'
    if p['method']=='MV':g=template('MV',prefix,seed,p['mv'],ref)
    else:
        if p['method']=='KLEIN':
            ui,g=klein_turn.make(8193,ref,prefix,seed,[p[k] for k in 'LBR'])
        else:ui,g=hybrid.make(8193,ref,prefix,p['prompt'],seed,p['slot'],False)
        verify(ui,g)
    file=execute(g,child,'turn',prefix,'Sheet')
    with Image.open(file) as im:
        require(im.size==(2048,2048),'bad sheet')
        img=im.convert('RGB')
        img.info.clear()
        img.save(child/'views.png')
    require((child/'views.png').stat().st_size<=10485760,'size')
    if p['method']=='PATCH':
        delta=ImageChops.difference(Image.open(src).convert('RGB'),img)
        for i,k in enumerate('FLBR'):
            x,y=i%2*1024,i//2*1024
            if k!=p['slot']:require(not delta.crop((x,y,x+1024,y+1024)).getbbox(),'leak')
        if p['slot']=='F':img.crop((0,0,1024,1024)).save(child/'front.png')
    write(child/'generated.json',dict(seconds=round(time.monotonic()-start,3),image=sha(child/'views.png')))

def decide(response,n,api):
    if n==0:return 'REBUILD',0,None
    audit=response.get('audit',response)
    route,reasons=api['choose_route'](audit)
    best=response.get('best',n)
    if type(best) is not int or not 0<=best<=n:best=n
    if route=='ACCEPT':best=n
    return route,best,dict(audit=audit,reasons=reasons)

def process(i,row,api,model=send,render=generate,work=root):
    d=work/f'case{i}'
    d.mkdir()
    first=d/'v0'
    first.mkdir()
    shutil.copyfile(before/f'case{i}/views.png',first/'views.png')
    shutil.copyfile(shared/'output/Seneschal'/('gear07a_'+row['id'])/'text/text_00001_.png',first/'front.png')
    history=[]
    best=0
    try:
        for n in range(MAX+1):
            folder=d/f'v{n}'
            (folder/'task.txt').write_text(prompt(row,i,n,history),encoding='utf8')
            with worker:response=model(i,n,folder)
            write(folder/'response.json',response)
            route,best,details=decide(response,n,api)
            write(folder/'decision.json',dict(route=route,best=best,details=details))
            if n==MAX or route not in ('REBUILD','FIX_LOCAL'):break
            plan=validate(response.get('plan'),n,route,row,details['audit'] if details else None)
            history.append(dict(version=n,route=route,plan=plan,
                                observations=[v['what'] for v in details['audit']['defects']] if details else []))
            with gpu:render(d,n+1,plan,1000+100*i+n)
        outcome=dict(id=row['id'],best=best,generated=n,route=route,accepted=route=='ACCEPT')
    except Exception as e:
        (d/'failure.log').write_text(traceback.format_exc(),encoding='utf8')
        outcome=dict(id=row['id'],best=best,generated=len(list(d.glob('v*/generated.json'))),route='STOP_ERROR',accepted=False,error=type(e).__name__)
    write(d/'outcome.json',outcome)
    return outcome

if __name__=='__main__':
    rows,api=check_inputs()
    if sys.argv[1:]!=['--live']:raise SystemExit('Use --live only for a new paid batch')
    root.mkdir()
    start=time.monotonic()
    # One official worker and one serialized GPU. No agent can submit its own commands.
    with ThreadPoolExecutor(2) as pool:
        jobs=[pool.submit(process,i,row,api) for i,row in enumerate(rows,1)]
        results=[f.result() for f in jobs]
    write(root/'terminal.json',dict(seconds=round(time.monotonic()-start,3),results=results))
    print('Ended:',len(results),'items,',sum(x['generated'] for x in results),'attempts,',
          sum(x['route']=='STOP_ERROR' for x in results),'technical stops')
