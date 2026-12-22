"""Keep the same BiRefNet and SeneschalSheet nodes as the six-view trial."""
import json,shutil,sys,time
from pathlib import Path
from urllib.request import Request,urlopen
from PIL import Image,ImageChops
sys.path.insert(0,str(Path(__file__).resolve().parent))
from generate import root,read,sha,out,originals,weights

def request(endpoint,payload=None):
    url='http://127.0.0.1:8193/'+endpoint
    req=url if payload is None else Request(url,json.dumps(payload).encode(),{'Content-Type':'application/json'})
    with urlopen(req,timeout=35) as f:return json.load(f)

def process(arm,index,source):
    d=root/arm/f'case{index}'
    stamp=read(d/'verified.json')
    assert stamp['sha256']==weights[arm][1] and sha(source/'condition.png')==stamp['input']
    assert read(d/'run.json')['angles']==[0,90,180,270]
    dest=out/'gear07beta'/arm/f'case{index}'
    prefix='Seneschal/gear07beta/'+arm+f'/case{index}'
    if not (d/'pack.job').exists():
        assert not dest.exists()
        g={}
        def add(kind,**inputs):
            k=str(len(g)+1)
            g[k]={'class_type':kind,'inputs':inputs}
            return [k,0]
        batch=None
        for a in [0,90,180,270]:
            src=d/f'angle_{a:03}.png'
            assert sha(src)==stamp['angles'][str(a)]
            name=prefix+'/'+src.name
            input_file=out.parents[1]/'input'/name
            input_file.parent.mkdir(parents=True,exist_ok=True)
            if not input_file.exists():shutil.copyfile(src,input_file)
            assert sha(src)==sha(input_file)
            image=add('LoadImage',image=name)
            batch=image if batch is None else add('ImageBatch',image1=batch,image2=image)
        model=add('LoadBackgroundRemovalModel',bg_removal_name='birefnet.safetensors')
        mask=add('RemoveBackground',bg_removal_model=model,image=batch,resolution=1024)
        sheet=add('SeneschalSheet',images=batch,masks=mask)
        add('SaveImage',images=sheet,filename_prefix=prefix+'/Sheet')
        add('SaveImage',images=[sheet[0],1],filename_prefix=prefix+'/View')
        q=request('queue')
        assert not q['queue_running'] and not q['queue_pending']
        with (d/'pack.json').open('x') as f:json.dump(g,f,indent=2)
        pid=request('prompt',{'prompt':g})['prompt_id']
        (d/'pack.job').write_text(pid)
    pid=(d/'pack.job').read_text()
    deadline=time.monotonic()+1200
    while time.monotonic()<deadline:
        state=request('history/'+pid).get(pid)
        if state:
            if state['status']['status_str']!='success':
                raise RuntimeError([v.get('exception_message','')[:250] for k,v in state['status']['messages'] if k=='execution_error'])
            break
        time.sleep(1)
    else:raise TimeoutError(pid)
    validate(arm,index)

def validate(arm,i):
    d=root/arm/f'case{i}'
    dest=out/'gear07beta'/arm/f'case{i}'
    sheet=Image.open(dest/'Sheet_00001_.png').convert('RGB')
    assert sheet.size==(2048,2048)
    for j in range(4):
        x,y=j%2*1024,j//2*1024
        tile=Image.open(dest/f'View_{j+1:05}_.png').convert('RGB')
        assert tile.size==(1024,1024) and tile.getbbox()
        assert ImageChops.difference(tile,sheet.crop((x,y,x+1024,y+1024))).getbbox() is None
    sheet.info.clear()
    if not (d/'views.png').exists():sheet.save(d/'views.png')
    with Image.open(d/'views.png') as check:
        assert not check.info and check.tobytes()==sheet.tobytes() and (d/'views.png').stat().st_size<=10485760
    if arm=='beta4':
        prior=Path(f'outputs/gear07a-review/case{i}/task.txt')
        original=Path('outputs/ustye-gear01')/read(d/'verified.json')['item']/'review-v05.txt'
        if not (d/'task.txt').exists():shutil.copyfile(prior,d/'task.txt')
        assert sha(prior)==sha(original)==sha(d/'task.txt')
    return sha(d/'views.png')

if __name__=='__main__':
    arm=sys.argv[1]
    assert arm in weights
    for i,_,raw in originals():
        if not int(sys.argv[2])<=i<=int(sys.argv[3]):continue
        process(arm,i,raw)
        print(arm,i,'sheet verified',flush=True)
