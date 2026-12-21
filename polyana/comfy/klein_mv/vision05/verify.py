"""Recheck the sealed item, actual Direct reply and prototype decision without publication."""
from pathlib import Path
import sys,os,hashlib,json,runpy,re
here=Path(__file__).resolve().parent
run=Path(sys.argv[1])
audit=Path(sys.argv[2])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
assert sha(run/'lock.json')=='2cab5d8147a7875ca19406bfe04aa24eb3513b61e06c1a3fbedff7d4d0eaf82d'
seal=read(run/'lock.json')
for p in (here/'key.json',here/'brief.txt',audit/'reviewer_instruction_v05.md',run/'views.png',run/'v05.txt',run/'token.blend'):
    assert sha(p)==seal[p.name]
key=read(here/'key.json')
root=Path(os.environ['LOCALAPPDATA'])/'SeneschalDirect121'
job=(run/'v05.job').read_text().strip()
assert re.fullmatch('job-[a-f0-9]{32}',job)
folder=root/'state/jobs'/job
q,r=read(folder/'request.json'),read(folder/'result.json')
owner=(root/'owner.txt').read_text().strip()
assert r['request_key']==q['request_key']==owner+'-direct-ferry-v05'
assert r['job_id']==q['job_id']==job and r['terminal'] and r['state']=='succeeded'
assert q['task'].strip().replace('\r\n','\n')==(run/'v05.txt').read_text(encoding='utf-8-sig').strip()
assert q['vision']['mode']=='single_image' and len(q['input_files'])==1
assert q['input_files'][0]['sha256'].lower()==seal['views.png']
assert r['executor']['provider']=='deepseek-official' and r['executor']['model']=='deepseek-flash'
assert r['steps']==r['usage']['assistant_messages']==r['usage']['settlement_events']==1
answer=json.loads(r['answer']['text'])
controller=audit/'prototype/loop_controller.py'
assert sha(controller)=='8afb92dc39691907bec83d9bfb5c32a383f552e424c33e7fbc5b0d2bd5cc5066'
api=runpy.run_path(str(controller))
assert not api['validate_audit'](answer)
assert ''.join(answer['views'][k]['grade'] for k in 'FLBR')==key['grade']
for k in ('requirement_verdict','compatibility','defects','questions','action','fix'):
    assert answer[k]==key[k]
assert all(g=='P' for group in api['spatial_groups'](answer).values() for g in group)
state,decision=api['advance'](api['new_state']('ferry'),answer)
assert decision['route']==state['status']==key['controller']
sys.path.insert(0,str(here.parent/'geometry01'))
import geometry
o=geometry.analyze_sheet(run/'views.png')
assert o['analysis_status']=='measured' and not o['warnings']
assert [o['panels'][k]['major_hole_count'] for k in 'FLBR']==[1,0,1,0]
ratio=o['dimensions']['depth_to_width_height_normalized']
assert .12<=ratio<=.18
for name,value in [('answer.json',answer),('decision.json',decision)]:
    p=run/name
    if p.exists():assert read(p)==value
    else:p.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
print(key['grade'],answer['compatibility'],decision['route'],decision['reasons'],ratio)
