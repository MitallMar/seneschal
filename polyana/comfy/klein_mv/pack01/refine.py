"""Reuse the actual case 7 graph, changing only input and output paths."""
import sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'direct3d01'))
from run import read,save,sha,api,shared,copy
r=Path('outputs/pack01').resolve()
pix=r.with_name('pixal-ustye-01')/'input/Seneschal/Ustye01/pack'
prior=r.with_name('gear07d3')/'case7'
assert sha(prior/'graph.json')=='6e09fc14c6b611f01bd1188b7ab113f07125750057df2f0ab56783ed8f746de0'
assert sha(pix/'01_front.png')=='56f8b62bebad28905bd81f4bb4cb35148f60822eadc81f952d506c79ed195980'
g=read(prior/'graph.json')
prefix='Seneschal/pack01'
for k,key,p in [('1','image',pix/'01_front.png'),('4','model_file',r/'base.glb')]:
    target=prefix+'/'+p.name
    copy(p,shared/'input'/target)
    g[k]['inputs'][key]=target
g['22']['inputs']['filename_prefix']=prefix+'/refined'
save(r/'graph.json',g)
ticket=r/'ticket.txt'
if (r/'generation.json').exists():
    rec=read(r/'generation.json')
    assert all(sha(r/p)==rec[k] for k,p in [('model','refined.glb'),('base','base.glb'),('graph','graph.json')])
    print(rec);sys.exit()
out=shared/'output'/prefix
if not ticket.exists():
    assert not list(out.glob('refined*.glb')) and not any(api('queue').values())
    ticket.write_text(api('prompt',{'prompt':g})['prompt_id'])
pid=ticket.read_text()
for _ in range(1600):
    h=api('history/'+pid).get(pid)
    if h:break
    time.sleep(1)
else: raise TimeoutError(pid)
s=h['status']
save(r/'status.json',s)
assert s['status_str']=='success',str(s)[-800:]
a,b=[v['timestamp'] for k,v in s['messages'] if k in ('execution_start','execution_success')]
model,=out.glob('refined*.glb')
copy(model,r/'refined.glb')
save(r/'generation.json',dict(seconds=(b-a)/1000,model=sha(model),base=sha(r/'base.glb'),graph=sha(r/'graph.json'),source=sha(pix/'01_front.png')))
print((b-a)/1000)
