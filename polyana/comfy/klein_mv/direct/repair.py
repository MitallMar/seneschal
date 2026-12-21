"""Stage locally reviewed edit prompts. The archive is never a write target."""
from pathlib import Path
import shutil,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import read,here,images,sha,slots,items

root=Path('outputs')
series=sys.argv[1]
assert series in ['new','old']
origin=root/('gearblind01' if series=='old' else 'gearblind02')
run=root/'gearfix02' if series=='old' else origin
seq=items(origin/'items.json')
packet=root/'gearblind02-packets'/series
report=read(packet/'direct.json')
plans=read(here/(series+'-fix.json'))
keys=read(origin/'control.json')
assert plans.keys()<=keys.keys()
assert not (run/'fix.json').exists()
for i,obj in enumerate(seq,1):
    key=obj['id']
    if key not in plans: continue
    plan=plans[key]
    assert plan['slot'] in list(slots) and 0<len(plan['prompt'])<1200
    assert plan==report[key]['proposal']
    pos=slots.index(plan['slot'])
    assert report[key]['grade'][pos]=='X'
    if keys[key]['grade'][pos]!='X':
        # A separate, non-adopted trial to measure the cost of a false alarm.
        assert (series,key,plan['slot'])==('new','coffer','B')
    assert not (images/(run.name+'_'+key)/'fix').exists()
if series=='old':
    run.mkdir()
    shutil.copyfile(origin/'items.json',run/'items.json')
    for obj in seq:
        key=obj['id']
        if key not in plans: continue
        name=run.name+'_'+key
        (run/name).mkdir()
        (images.parents[1]/'input/Seneschal/MV'/name).mkdir(parents=True,exist_ok=False)
        folder=images/name/'turn'
        folder.mkdir(parents=True,exist_ok=False)
        original=images/(origin.name+'_'+key)/'turn/Sheet_00001_.png'
        shutil.copyfile(original,folder/original.name)
        assert sha(original)==sha(folder/original.name)
shutil.copyfile(here/(series+'-fix.json'),run/'fix.json')
print(series,len(plans),'reviewed edits staged')
