"""Carry identical maps onto an independently checked new rig version. No mesh shifts."""
import numpy as np
from pathlib import Path
import sys,shutil
sys.path.insert(0,str(Path(__file__).parent))
import skin
def carry(original,material,target):
    assert not (skin.root/'00-stage/STOP.md').exists()
    assert original.is_file() and target.is_relative_to(skin.mine)
    assert (material/'READY.md').is_file()
    before=skin.model
    j=skin.glb(before);k=skin.glb(original)
    checks={}
    for i,(p,q) in enumerate(zip(skin.surface(j),skin.surface(k),strict=True)):
        for name in ['v','n','uv','f','color']:checks[f'{i}_{name}']=np.array_equal(p[name],q[name])
    assert all(checks.values()),checks
    assert len(k[0]['skins'])==1 and len(k[0]['skins'][0]['joints'])==34
    assert all(len(a['channels'])==102 for a in k[0]['animations'])
    target.mkdir(exist_ok=False,parents=True)
    for name in ('BaseColor.png','ORM.png','Normal.png'):
        shutil.copyfile(material/name,target/name)
        assert skin.sha(target/name)==skin.sha(material/name)
    skin.model=original
    result=skin.variant(target,filename=original.name)
    result.update(authority=skin.sha(material/'READY.md'),mesh=skin.sha(before),checks=checks)
    skin.save(target/'proof.json',result)
    print(result)
if __name__=='__main__':carry(*[Path(p).resolve() for p in sys.argv[1:4]])
