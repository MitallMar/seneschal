"""Recreate and check the standalone modelling toolkit without caches or local logs."""
from pathlib import Path
import sys,zipfile
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from prepare import files
from viewer import templates
def toolkit():
    for k,s in files():yield k,s.encode()
    for k,s in templates():yield 'view/'+k,s.encode()
    for k in ('bench.gd','field.cjs','field.html','pixels.py','bounds.py','variants.py'):
        yield k,(here/k).read_text(encoding='utf-8').encode()
def package(src):
    target=src/'forge01.zip'
    with zipfile.ZipFile(target,'x') as z:
        for name,data in toolkit():
            path=src/name
            if not path.exists():path.write_bytes(data)
            assert path.read_bytes().rstrip(b'\n')==data.rstrip(b'\n'),name
            item=zipfile.ZipInfo(name,(2026,12,26,12,0,0))
            z.writestr(item,data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        assert not z.testzip() and {n:z.read(n) for n in z.namelist()}==dict(toolkit())
        print('PACKAGE_OK',len(z.namelist()),target.stat().st_size)
if __name__=='__main__':package(Path(sys.argv[1]))
