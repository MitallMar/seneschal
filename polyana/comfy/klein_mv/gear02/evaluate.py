"""Audit only completed batches. Verify artifacts and commands against the original answers."""
import sys, re
from collections import Counter
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
import loop as g
from resume_shield import fix

def save(p,object):
    if p.exists():assert g.read(p)==object
    else:g.write(p,object)

def audit():
    rows,api=g.check_inputs()
    human=g.read(g.root/'control.json')
    assert g.sha(g.root/'control.json')=='bf20dc92ba7f56f16141509fcae8925982ca23b705894d09771fbcd93ac69e72'
    assert g.read(g.here/'control.json')==human
    tally=Counter()
    methods=Counter()
    fronts=Counter()
    usage=Counter()
    jobs=set()
    times=[]
    summary={}
    for i,row in enumerate(rows,1):
        d=g.root/f'case{i}'
        k=row['id']
        chosen=g.read(d/('resumed.json' if i==4 else 'outcome.json'))
        assert chosen['id']==k and chosen['generated']==3
        assert {p.name for p in d.glob('v*') if p.is_dir()}=={'v0','v1','v2','v3'}
        assert g.sha(d/'v0/views.png')==g.sha(g.before/f'case{i}/views.png')
        baseline=g.read(g.base/'control.json')[k]['grade']
        info=dict(codex=human[k]['best'],deepseek=chosen['best'],accepted=chosen['accepted'],route=chosen['route'],baseline=baseline,versions=[])
        history=[]
        for n in range(4):
            path=d/f'v{n}'
            job=(path/'job.txt').read_text().strip()
            assert re.fullmatch('job-[a-f0-9]{32}',job)
            result=g.read(g.state/'jobs'/job/'result.json')
            times.extend([result['started_at'],result['finished_at']])
            answer=(fix if (i,n)==(4,2) else g.decode)(result['answer']['text'])
            assert answer==g.read(path/'response.json')
            assert g.prompt(row,i,n,history)==(path/'task.txt').read_text(encoding='utf8')
            route,best,details=g.decide(answer,n,api)
            assert g.read(path/'decision.json')==dict(route=route,best=best,details=details)
            u=result['usage']
            usage.update(fresh=u['uncached_input_tokens'],cache=u['cache_read_tokens'],output=u['output_tokens'],tokens=u['total_tokens'],ms=result['duration_ms'])
            if n:
                cmd=g.read(path/'command.json')
                assert cmd['plan']==plan and cmd['seed']==1000+100*i+n-1
                check=g.read(path/'generated.json')
                assert g.sha(path/'views.png')==check['image']
                prefix=g.shared/'output/Seneschal/gear07b'/d.name/path.name/'turn'
                full=Image.open(prefix/'Sheet_00001_.png').convert('RGB')
                assert full.size==(2048,2048)
                assert full.tobytes()==Image.open(path/'views.png').tobytes()
                for j,slot in enumerate('FLBR'):
                    x,y=1024*(j%2),1024*(j//2)
                    tile=Image.open(prefix/f'View_{j+1:05}_.png').convert('RGB')
                    assert tile.tobytes()==full.crop((x,y,x+1024,y+1024)).tobytes()
                for event in path.glob('*.job'):
                    pid=event.read_text().strip()
                    assert pid not in jobs
                    jobs.add(pid)
                model=details['audit']
                deep=''.join(model['views'][s]['grade'] for s in 'FLBR')
                grade=human[k]['grade'][n-1]
                tally.update(a+b for a,b in zip(grade,deep,strict=True))
                methods.update([plan['method']])
                fronts.update([plan['front']])
                info['versions'].append(dict(n=n,source=plan['source'],front=plan['front'],method=plan['method'],
                        grade=grade,direct=deep,action=model['action'],route=route,best=best,seconds=check['seconds']))
            if n<3:
                plan=g.validate(answer['plan'],n,route,row,details['audit'] if details else None)
                history.append(dict(version=n,route=route,plan=plan,
                    observations=[x['what'] for x in details['audit']['defects']] if details else []))
        assert chosen['route']==route and chosen['best']==best
        summary[k]=info
    assert len(jobs)==21+sum(n for op,n in fronts.items() if op!='KEEP')
    assert sum(tally.values())==84 and usage['fresh']+usage['cache']+usage['output']==usage['tokens']
    usage['usd_offpeak']=round((usage['fresh']*.15+usage['cache']*.003+usage['output']*.6)/1_000_000,9)
    score=dict(items=summary,grades=dict(tally),operations=dict(fronts),turns=dict(methods),jobs=len(jobs),usage=dict(usage))
    save(g.here/'scores.json',score)
    print(tally,fronts,methods,len(jobs),usage,min(times),max(times))
    print('Generation seconds',sum(r['seconds'] for item in summary.values() for r in item['versions']))
    print('Initial',Counter(''.join(i['baseline'] for i in summary.values())))
    for a in ('codex','deepseek'):
        print(a,Counter(''.join((i['versions'][i[a]-1]['grade'] if i[a] else i['baseline']) for i in summary.values())))
    return score
if __name__=='__main__':audit()
