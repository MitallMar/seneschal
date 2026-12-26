"""Transfer the three selected maps only after an exact check against the F01 UV reference."""
from pathlib import Path
import sys,shutil
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
import skin
def move_to(approved,version,target,approval):
    assert not (skin.root/'00-stage/STOP.md').exists()
    assert approval.is_file() and (version/'READY.md').is_file()
    assert 'принято' in approval.read_text(encoding='utf-8-sig').splitlines()[0].lower()
    assert approved.is_dir() and version.is_dir() and target.is_relative_to(skin.mine)
    old=skin.model
    new=version/'F01.glb'
    assert skin.sha(skin.source/'atlas.json')==skin.sha(version/'atlas.json')
    a=skin.glb(old);b=skin.glb(new)
    assert a[0]['materials']==b[0]['materials']
    checks={}
    for i,(p,q) in enumerate(zip(skin.surface(a),skin.surface(b),strict=True)):
        for k in ('v','n','uv','f','color'):
            checks[f'{i}_{k}']=np.array_equal(p[k],q[k])
    assert all(checks.values()),checks
    assert {q['name'] for q in b[0]['animations']}=={'F01_Sidestep','F01_Sweep','F01_Brake'}
    target.mkdir(exist_ok=False,parents=True)
    for n in ('BaseColor.png','ORM.png','Normal.png'):
        shutil.copyfile(approved/n,target/n)
        assert skin.sha(approved/n)==skin.sha(target/n)
    skin.model=new
    result=skin.variant(target)
    result.update(base_mesh=skin.sha(old),atlas=skin.sha(version/'atlas.json'),control=checks,approval=skin.sha(approval))
    skin.save(target/'proof.json',result)
    print(result)
if __name__=='__main__':move_to(*[Path(p).resolve() for p in sys.argv[1:]])
