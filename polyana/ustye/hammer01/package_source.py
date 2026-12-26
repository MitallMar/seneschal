"""Copy the versioned constructor sources and create the library package in a fresh directory."""
from pathlib import Path
import sys,zipfile,hashlib,shutil
src=Path(__file__).parent
files=['forge.py','family.json','constructor.pyw','make.py','batch_probe.py','figure.py','audit_mesh.py','validate.py',
       'icons.py','finish/finish.py','finish/README.md','finish/compare.py','REVIEW.md','shoot.gd']
def payload(name):
    data=(src/name).read_bytes().replace(b'\r\n',b'\n')
    # Preserve the text terminators of the frozen v01 archive across Git checkouts.
    if name in ('audit_mesh.py','shoot.gd'):data=data.rstrip(b'\n')+b'\n\n'
    return data
def package(art):
    d=art/'source'
    d.mkdir(exist_ok=False,parents=True)
    (d/'finish').mkdir()
    with zipfile.ZipFile(d/'forge01.zip','x') as out:
        for name in files:
            data=payload(name)
            local=d/name if name!='REVIEW.md' else art/name
            if local.exists():raise FileExistsError(local)
            local.write_bytes(data)
            z=zipfile.ZipInfo(name,date_time=(2026,12,26,0,0,0))
            out.writestr(z,data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(d/'forge01.zip') as inp:
        for name in files:
            assert inp.read(name)==payload(name)
    print(len(files),hashlib.sha256((d/'forge01.zip').read_bytes()).hexdigest())
if __name__=='__main__':package(Path(sys.argv[1]))
