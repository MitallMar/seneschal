"""Compare instructions on the same images. No paid calls, no raw replies in the summary."""
import json,sys,os,re
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from pack import read,slots,sha,freeze
from score import tally

def choose(a,b):
    # A missing decision is not a successful detection. Guard against flagging everything.
    before,after=a['counts'],b['counts']
    return (after['XX']>before['XX'] and after['PX']<=before['PX']
            and after['PU']+after['XU']<=before['PU']+before['XU']
            and b['valid']==5 and b['valid']>=a['valid'])

def aggregate(records):
    d={k:sum(r[k] for r in records) for k in ('fresh','cache','output','total','ms')}
    assert d['total']==d['fresh']+d['cache']+d['output']
    d['usd_offpeak']=round((d['fresh']*.15+d['cache']*.003+d['output']*.6)/1_000_000,9)
    return d

def main():
    root=Path('outputs/vision-skill03')
    run=Path('outputs/ustye-five01')
    state=Path(os.environ['LOCALAPPDATA'])/'SeneschalDirect121/state'
    owner=(state.parent/'owner.txt').read_text().strip()
    job=(root/'design-job.txt').read_text().strip()
    assert re.fullmatch('job-[a-f0-9]{32}',job)
    folder=state/'jobs'/job
    design=read(folder/'result.json')
    req=read(folder/'request.json')
    assert design['job_id']==job and design['request_key']==owner+'-direct-vskill03-design'
    assert design['state']=='succeeded' and design['steps']==1 and design['executor']['provider']=='deepseek-official'
    assert req['input_files'][0]['sha256'].lower()==sha(Path('outputs/gearblind02-packets/old/case4/views.png'))
    assert req['task'].strip().replace('\r\n','\n')==(root/'develop.txt').read_text(encoding='utf-8-sig').strip()
    candidate=design['answer']['text'].split('BEGIN_SKILL')[1].split('END_SKILL')[0].strip()
    assert candidate.replace('\r\n','\n')==(here/'candidate.txt').read_text(encoding='utf-8').strip()
    u=design['usage']
    rows=[dict(ms=design['duration_ms'],fresh=u['uncached_input_tokens'],cache=u['cache_read_tokens'],
               output=u['output_tokens'],total=u['total_tokens'])]
    summary={'development':aggregate(rows)}
    control={k:{'grade':v[0]} for k,v in read(run/'control.json').items()}
    for arm,brief in [('base',here.parent/'brief.txt'),('trial',here/'candidate.txt')]:
        folder=root/arm
        freeze(run,folder,brief)
        report=read(folder/'direct.json')
        grades={k:v['grade'] for k,v in report.items()}
        met=[r['stats'] for r in report.values()]
        rows.extend(met)
        summary[arm]=dict(grades=grades,counts=tally(control,grades),stats=aggregate(met),
                          valid=sum(o['schemaOK'] for o in report.values()),lock=sha(folder/'locked.json'))
    for i in range(1,6):
        assert sha(root/f'base/case{i}/views.png')==sha(root/f'trial/case{i}/views.png')
    summary['combined']=aggregate(rows)
    summary['adopt']=choose(summary['base'],summary['trial'])
    rotation=read(root/'rotation.json')
    assert set(rotation)=={'prong','pin','tag','greave'}
    correct=read(Path('outputs/gearblind02/control.json'))['greave']['grade']
    gold={k:(correct if k=='greave' else control[k]['grade'])[1::2] for k in rotation}
    assert gold==dict(tag='PP',greave='PP',pin='XX',prong='XX')
    extra=[x['stats'] for x in rotation.values()]
    separate={'expected':gold,'observed':{k:v['grade'] for k,v in rotation.items()},
              'stats':aggregate(extra),'overall':aggregate(rows+extra)}
    for filename,data in [('scores.json',summary),('rotation-scores.json',separate)]:
        result=json.dumps(data,indent=2)+'\n'
        print(result)
        if '--save' in sys.argv:
            p=here/filename
            if p.exists(): assert read(p)==data
            else: p.write_text(result,encoding='utf-8')

if __name__=='__main__':
    def example(hits,false=0,unknown=0,valid=5):
        return dict(counts=dict(XX=hits,PX=false,PU=0,XU=unknown),valid=valid)
    assert choose(example(8),example(9))
    for bad in [example(8),example(10,1),example(9,unknown=1),example(10,valid=4)]:
        assert not choose(example(8),bad)
    if '--self-test' not in sys.argv: main()
