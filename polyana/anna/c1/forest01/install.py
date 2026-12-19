"""Add new files only, requiring both a clean namespace and a matching stage."""
from pathlib import Path
import hashlib,json,sys,shutil
lab=Path("C:/Polyana/_work/AnnaForest01")
src=Path("C:/Polyana/00/03_Codex/Anna_C1/UE59_FitW")
project=Path("C:/Polyana/Unreal/Forest59_1212")
stage=lab/"Copy"
def sha(p):
    return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def gather():
    for folder in ("MetaHumans","Wardrobe","Anna/Eyes","Anna/F6","Anna/Figure","Anna/HairE"):
        for p in (src/"Content"/folder).rglob("*.uasset"):
            if folder=="Anna/Eyes" and p.stem not in ("MI_Anna_L","MI_Anna_R","T_AnnaIris_11"):continue
            if folder=="Anna/HairE" and p.stem in ("AnnaE","AnnaFringe","BindE","BindFringe"):continue
            yield p.relative_to(src),p
    host=lab/'Host'
    plug=host/'Plugins/ForestAnna'
    for p in [*sorted((plug/'Source').rglob('*.*')),plug/'Binaries/Win64/UnrealEditor-ForestAnna.dll',plug/'Binaries/Win64/UnrealEditor.modules',plug/'ForestAnna.uplugin']:
        yield p.relative_to(host),p
if __name__=="__main__":
    mode=sys.argv[1]
    assert mode in ('Stage','Live')
    dst=stage if mode=='Stage' else project
    assert (dst/'Polyana.uproject').is_file() and not dst.is_symlink()
    table=dict(gather())
    assert len(table)>200
    files={k.as_posix():sha(v) for k,v in table.items()}
    for key in table:
        p=dst/key
        assert p.resolve().is_relative_to(dst.resolve()) and not p.exists(),p
    if mode=='Live':
        assert files==json.loads((lab/'Stage/files.json').read_text())
        assert all(sha(stage/k)==v for k,v in files.items())
        assert (lab/'Stage/verified.json').is_file()
    with (lab/mode/'files.json').open('x') as out:json.dump(files,out,indent=2)
    for key,source in table.items():
        p=dst/key
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as fd,source.open('rb') as rd:shutil.copyfileobj(rd,fd)
        assert sha(p)==files[key.as_posix()]
    print(dst,len(files),sum(p.stat().st_size for p in table.values()))
