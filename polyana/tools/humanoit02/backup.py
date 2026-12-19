"""Keep a local rollback copy of initial imported material instances before changing parents."""
import json,shutil,sys
from pathlib import Path
lab=Path(sys.argv[1]).resolve()
assert lab==Path('C:/Polyana/00/03_Codex/Humanoit02')
residents=json.loads(Path(__file__).with_name('residents.json').read_text(encoding='utf8'))
mats=[p for r in residents for p in json.loads((lab/'logs'/(r['id']+'-objects.json')).read_text()) if '/Materials/' in p]
assert len(mats)==len(set(mats))==89
assert not (lab/'backup-import').exists()
for p in mats:
    assert p.startswith('/Game/Townsfolk/') and '..' not in p
    rel=p[6:]+'.uasset'
    path=(lab/'UE59/Content'/rel).resolve(strict=True)
    assert path.is_relative_to(lab/'UE59/Content/Townsfolk')
    bk=lab/'backup-import'/rel
    bk.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(path,bk)
    assert bk.read_bytes()==path.read_bytes()
print(len(mats),'ok')
