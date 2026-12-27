"""Vulkan compute only. The reported aggregate is a sum of per-set medians."""
from pathlib import Path
import json,re,subprocess,sys,hashlib,statistics,csv
root,sets,cli=map(Path,sys.argv[1:4])
files=sorted(sets.glob('*.ntc'))
assert len(files)==14
for f in files:
    assert hashlib.sha256(f.read_bytes()).hexdigest()==json.loads(f.with_suffix('.json').read_text('utf8'))['sha256']
for d in ['logs','tables','out']:(root/d).mkdir(exist_ok=True,parents=True)
def run(f,on,tag,export=False):
    mode='cv' if on else 'std'
    args=[str(cli),str(f),'--vk','--adapter','0','--coopVec' if on else '--no-coopVec','--no-dithering','--benchmark','101','-D','--saveMips']
    if export:
        dst=root/'out'/mode
        dst.mkdir(exist_ok=True)
        args.extend(['-i',str(dst),'-F','PNG'])
    p=subprocess.run(args,capture_output=True,timeout=90,encoding='utf8',errors='replace')
    s=p.stdout+p.stderr
    (root/'logs'/(tag+'_'+f.stem+'_'+mode+'.log')).write_text(s,encoding='utf8')
    assert p.returncode==0 and 'RTX 5070 Ti with Vulkan API' in s and ('CoopVec [Y]' if on else 'CoopVec [N]') in s,s[-640:]
    return float(re.search(r'Median decompression time over 101 iterations: ([0-9.]+) ms',s)[1])
for toggle in [False,True]:run(sets/'hewn.ntc',toggle,'warmup',True)
data=[]
for i in range(3):
    for j,f in enumerate(files if i%2==0 else files[::-1]):
        order=[False,True] if (i+j)%2==0 else [True,False]
        vals={key:run(f,key,str(i+1)) for key in order}
        data.append(dict(block=i+1,name=f.stem,coop_first=order[0],baseline=vals[False],coop=vals[True]))
    print('block',i+1,round(sum(x['baseline'] for x in data if x['block']==i+1),3),round(sum(x['coop'] for x in data if x['block']==i+1),3),flush=True)
rows={}
for f in files:
    times=[statistics.median(v[k] for v in data if v['name']==f.stem) for k in ('baseline','coop')]
    rows[f.stem]=times+[round(times[0]/times[1],3)]
total=[round(sum(r[i] for r in rows.values()),4) for i in [0,1]]
result={'unit':'ms','benchmark':101,'rounds':3,'mode':'Vulkan, full mip chains','records':rows,'sum':total,'factor':round(total[0]/total[1],3)}
(root/'tables/result.json').write_text(json.dumps(result,indent=2),'utf8')
with (root/'tables/blocks.csv').open('w',newline='') as fp:
    writer=csv.DictWriter(fp,fieldnames=data[0].keys());writer.writeheader();writer.writerows(data)
print(result)
