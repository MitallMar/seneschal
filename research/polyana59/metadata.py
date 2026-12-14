"""Compare live metadata and hashes of any changed entries against the verified copy."""
import os,hashlib,csv,json
from pathlib import Path
audit=Path(__file__).resolve().parent
root=audit.parent
if root!=Path('C:/Polyana') or root.resolve()!=root:raise SystemExit('Wrong directory')
with (audit/'C.csv').open(encoding='utf-8-sig',newline='') as f:
    files={p:(int(s),int(t)) for p,s,t,k in list(csv.reader(f,delimiter=';'))[1:]}
with (audit/'verified.csv').open(encoding='utf-8-sig',newline='') as f:
    hashes={r['Path']:r['SHA256'] for r in csv.DictReader(f,delimiter=';')}
assert len(files)==155734 and set(hashes)==set(files)
remaining=set(files)
extra=[]
changed=[]
size=0
def visit(folder):
    global size
    with os.scandir(folder) as entries:
        for item in entries:
            p=Path(item.path)
            key=p.relative_to(root).as_posix()
            if key.casefold() in {'_audit','harness/_keys','harness/_source'}:continue
            st=item.stat(follow_symlinks=False)
            if st.st_file_attributes&1024:raise RuntimeError('Check reparse point '+key)
            if item.is_dir(follow_symlinks=False):
                visit(p)
                continue
            size+=st.st_size
            if key not in files:
                extra.append((key,st.st_size))
                continue
            remaining.remove(key)
            if (st.st_size,int(st.st_mtime))!=files[key]:
                with p.open('rb') as f:
                    if hashlib.file_digest(f,'sha256').hexdigest()!=hashes[key]:
                        changed.append(key)
visit(root)
data={'missing':sorted(remaining),'changed':changed,'extra':extra,'size':size}
print(len(remaining),sorted(remaining)[:10],len(changed),changed[:15],len(extra),sum(s for _,s in extra),size)
out=audit/'after'/('metadata-'+str(__import__('time').time_ns())+'.json')
out.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
if remaining or changed:raise SystemExit('Review metadata differences')
