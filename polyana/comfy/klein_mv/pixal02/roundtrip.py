"""Controller accepts only an exact scheduled batch from the isolated worker."""
import sys,shutil,time
from pathlib import Path
from PIL import Image
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'pixal01'),str(here.parents[1]/'pixal_orc')]
import run as first,workflow
from run import sha,read,put,request,shared
old=first.root
root=first.root=Path('outputs/gear07round').resolve()
template=first.template.with_name('3d_pixal3d_multi_views.json')

assert sha(template)=='b4810926f7c2e0acfa1f13ff97888a257ad1c0990e76f4bd887679268de1d7d0'
def prepare():
    rows=first.tasks()
    archive=read(here.parent/'pixal01/scores.json')['rows']
    queue=[]
    for i,item in enumerate(rows,1):
        d=root/f'case{i}'
        d.mkdir(exist_ok=True)
        src=old/d.name
        k=item['id']
        assert sha(src/'model.glb')==archive[k]['sha256']
        assert sha(src/'views.png')==archive[k]['sheet']
        assert sha(src/'task.txt')==sha(Path('outputs/gear07a-review')/d.name/'task.txt')
        if not (d/'task.txt').exists():shutil.copyfile(src/'task.txt',d/'task.txt')
        prefix='Seneschal/gear07round/'+d.name
        g=workflow.build(template,'pbr',3)[1]
        assert 'multiview' in g['319']['inputs']['unet_name']
        for key in [193,192,348,351,353,312,349,350,352,340,344,343,346,380]:del g[str(key)]
        g['372']['inputs']['filename_prefix']=prefix+'/model'
        inputs={}
        with Image.open(src/'views.png') as im:
            for j,(tag,slot,node) in enumerate(zip('FLBR',['front','left','back','right'],['338','341','342','345'])):
                x,y=j%2*1024,j//2*1024
                tile=im.crop((x,y,x+1024,y+1024))
                ref=Image.open(src/(tag+'.png'))
                black=Image.new('RGB',ref.size)
                black.paste(ref,(0,0),ref)
                assert tile.tobytes()==black.tobytes()
                name=prefix+'/'+tag+'.png'
                p=shared/'input'/name
                p.parent.mkdir(parents=True,exist_ok=True)
                if not p.exists():tile.save(p)
                assert Image.open(p).tobytes()==tile.tobytes()
                inputs[tag]=sha(p)
                g[node]['inputs']['image']=name
                g['324']['inputs'][slot]=[node,0]
        put(d/'graph.json',g)
        put(d/'inputs.json',inputs)
        queue.append(dict(case=i,id=k,views=list(inputs),graph=sha(d/'graph.json')))
    put(root/'plan.json',queue)
    return queue

def execute(row):
    d=root/f"case{row['case']}"
    target=shared/'output/Seneschal/gear07round'/d.name
    assert sha(d/'graph.json')==row['graph']
    q=request('queue')
    assert not target.exists() and not q['queue_running'] and not q['queue_pending']
    with (d/'ticket.txt').open('x') as f:
        pid=request('prompt',{'prompt':read(d/'graph.json')})['prompt_id']
        f.write(pid)
    for _ in range(1200):
        h=request('history/'+pid).get(pid)
        if h:break
        time.sleep(1)
    else:raise TimeoutError(pid)
    status=h['status']
    put(d/'status.json',status)
    assert status['status_str']=='success',str(status)[-500:]
    a,b=[v['timestamp'] for k,v in status['messages'] if k in ['execution_start','execution_success']]
    model,=target.glob('model*.glb')
    shutil.copyfile(model,d/'model.glb')
    assert sha(model)==sha(d/'model.glb')
    put(d/'generation.json',dict(seconds=(b-a)/1000,model=sha(model),graph=row['graph']))
    first.render(row['case'])
    put(worker/(d.name+'.done'),dict(case=row['case'],seconds=(b-a)/1000,status='ok'))
if __name__=='__main__':
    worker=Path((root/'worker.txt').read_text(encoding='utf-8-sig').strip())
    queue=prepare()
    if sys.argv[1]=='prepare':put(worker/'plan.json',queue)
    elif sys.argv[1]=='run':
        assert read(worker/'submit.json')==[x['graph'] for x in queue]
        for row in queue:
            if not (worker/f"case{row['case']}.done").exists():execute(row)
