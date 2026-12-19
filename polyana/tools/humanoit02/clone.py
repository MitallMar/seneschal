"""Create, or hash check, the small dedicated editor copy from the original laboratory manifest."""
from pathlib import Path
import csv, hashlib, shutil, sys, json

lab=Path(sys.argv[1]).resolve()
assert lab==Path('C:/Polyana/00/03_Codex/Humanoit02')
src=lab.parent/'Anna_C1/UE59_FigureW'
dest=lab/'UE59'
manifest=lab.parent/'Humanoit01/logs/source_manifest.csv'
files=list(csv.DictReader(manifest.read_text(encoding='utf-8-sig').splitlines()))
assert len(files)==249 and len(set(entry['path'] for entry in files))==len(files)
assert json.loads((src/'AnnaC1.uproject').read_text(encoding='utf-8-sig'))['EngineAssociation']=='5.9'
def check(root):
    total=0
    for entry in files:
        p=(root/entry['path']).resolve(strict=True)
        assert p.is_relative_to(root) and p.is_file()
        assert p.name=='AnnaC1.uproject' or p.relative_to(root).parts[0] in ['Config','Content']
        assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest().upper()==entry['sha256'],entry['path']
        total+=p.stat().st_size
    print(root.name,len(files),'ok',total,flush=True)
check(src)
if sys.argv[2:] == ['create']:
    dest.mkdir()
    for entry in files:
        rel=entry['path']
        (dest/rel).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src/rel,dest/rel)
    shutil.copyfile(manifest,lab/'logs/source_manifest.csv')
check(dest)
