"""Verify the frozen test and the prototype's routing without changing any working state."""
from pathlib import Path
from collections import Counter
import hashlib,json,os,re,runpy,sys
from PIL import Image,ImageChops
here=Path(__file__).resolve().parent
base,out,audit=map(Path,sys.argv[1:4])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def record(name,d):
    p=out/name
    if p.exists():assert read(p)==d
    else:p.write_text(json.dumps(d,indent=2,ensure_ascii=False),encoding='utf8')
assert sha(out/'lock.json')=='1c506e9b6c12402ebbe5130dc61fef22e68019453da0e104ce4ed73865046e12'
assert sha(base/'lock.json')=='2cab5d8147a7875ca19406bfe04aa24eb3513b61e06c1a3fbedff7d4d0eaf82d'
control=read(base/'lock.json')
for p in (base/'token.blend',base/'views.png',base/'v05.txt',here/'brief.txt',audit/'reviewer_instruction_v05.md'):
    assert sha(p)==control[p.name]
lock=read(out/'lock.json')
for p in (here/'defects.json',here/'render_defects.py',out/'views.png',base/'v05.txt'):
    assert sha(p)==lock[p.name]
root=Path(os.environ['LOCALAPPDATA'])/'SeneschalDirect121'
def fetch(folder):
    job=(folder/'v05.job').read_text().strip()
    assert re.fullmatch('job-[a-f0-9]{32}',job)
    loc=root/'state/jobs'/job
    q,r=read(loc/'request.json'),read(loc/'result.json')
    assert r['job_id']==q['job_id']==job and r['request_key']==q['request_key']
    assert r['terminal'] and r['state']=='succeeded' and r['steps']==1
    assert len(q['input_files'])==1 and q['vision']['mode']=='single_image'
    assert sha(folder/'views.png')==q['input_files'][0]['sha256'].lower()
    return q,r
q0,r0=fetch(base)
q,r=fetch(out)
assert q['request_key']==(root/'owner.txt').read_text().strip()+'-direct-ferry-v05-b'
assert q['task']==q0['task'] and q['constraints']==q0['constraints']
assert r['executor']['session_id']!=r0['executor']['session_id']
assert r['executor']['provider']=='deepseek-official' and r['executor']['model']=='deepseek-flash'
assert r['usage']['assistant_messages']==r['usage']['settlement_events']==1
key=read(here/'defects.json')
answer=json.loads(r['answer']['text'])
cl=audit/'prototype/loop_controller.py'
assert sha(cl)=='8afb92dc39691907bec83d9bfb5c32a383f552e424c33e7fbc5b0d2bd5cc5066'
api=runpy.run_path(str(cl))
assert not api['validate_audit'](answer)
assert ''.join(answer['views'][k]['grade'] for k in 'FLBR')==key['grade']
for k in ('requirement_verdict','compatibility','action','fix'):
    assert answer[k]==key[k]
assert Counter(row['slot'] for row in answer['defects'])==Counter(row[0] for row in key['changes'])
state,decision=api['advance'](api['new_state']('ferry'),answer)
assert decision['route']==state['status']==key['controller']
orig=Image.open(base/'views.png')
test=Image.open(out/'views.png')
assert orig.size==test.size==(2048,2048)
for i,slot in enumerate('FLBR'):
    x,y=1024*(i%2),1024*(i//2)
    box=(x,y,x+1024,y+1024)
    assert bool(ImageChops.difference(orig.crop(box),test.crop(box)).getbbox())==(slot!=key['control'])
sys.path.insert(0,str(here.parent/'geometry01'))
import geometry
o=geometry.analyze_sheet(out/'views.png')
assert [o['panels'][s]['major_hole_count'] for s in 'FLBR']==[1,0,0,0]
widths=[o['panels'][s]['bbox']['width'] for s in 'FLBR']
assert .12<=widths[1]/widths[0]<=.18<widths[3]/widths[0]
record('answer.json',answer)
record('decision.json',decision)
print(key['grade'],widths,decision['route'],decision['reasons'])
for row in answer['defects']:print(row['slot'],row['what'])
