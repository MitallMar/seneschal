"""Single-use continuation from the saved model command. Does not resubmit v2."""
import hashlib,json,sys,re,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import loop as g

def fix(text):
    assert hashlib.sha256(text.encode()).hexdigest()=='e9bc20f1e403fea5843b6c28105828188eacd41a6f31097e97fc3e93c230f8d7'
    seen=[]
    def preserve(pairs):
        if len(dict(pairs))==len(pairs):return dict(pairs)
        assert [k for k,_ in pairs]==['L','basis','R','basis']
        d=dict(pairs)
        d['basis']=pairs[1][1]+' '+pairs[3][1]
        seen.append(d)
        return d
    r=json.loads(text,object_pairs_hook=preserve)
    assert seen==[r['audit']['spatial']['rotation_90']]
    return r

if __name__=='__main__':
    rows,api=g.check_inputs()
    d=g.root/'case4'
    row=rows[3]
    assert row['id']=='shield_q01' and not (d/'v3').exists()
    assert g.read(d/'outcome.json')['generated']==2
    job=(d/'v2/job.txt').read_text().strip()
    assert re.fullmatch('job-[a-f0-9]{32}',job)
    r=g.read(g.state/'jobs'/job/'result.json')
    assert r['state']=='succeeded' and r['job_id']==job
    assert r['request_key']==os.environ['CODEX_THREAD_ID']+'-direct-gear07b-4-2'
    history=[]
    for n in range(3):
        here=d/f'v{n}'
        response=g.read(here/'response.json') if n<2 else fix(r['answer']['text'])
        route,best,details=g.decide(response,n,api)
        plan=g.validate(response['plan'],n,route,row,details['audit'] if details else None)
        if n<2:assert plan==g.read(d/f'v{n+1}/command.json')['plan']
        history.append(dict(version=n,route=route,plan=plan,
                            observations=[x['what'] for x in details['audit']['defects']] if details else []))
    if sys.argv[1:]!=['--live']:raise SystemExit('Validated the saved command only')
    g.write(here/'response.json',response)
    g.write(here/'decision.json',dict(route=route,best=best,details=details))
    g.generate(d,3,plan,1402)
    last=d/'v3'
    (last/'task.txt').write_text(g.prompt(row,4,3,history),encoding='utf8')
    response=g.send(4,3,last)
    g.write(last/'response.json',response)
    route,best,details=g.decide(response,3,api)
    g.write(last/'decision.json',dict(route=route,best=best,details=details))
    g.write(d/'resumed.json',dict(id=row['id'],best=best,generated=3,route=route,accepted=route=='ACCEPT'))
    print('All seven chains completed')
