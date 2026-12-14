"""Copy the reviewed C manifest to an independent tree. No overwrite or deletion."""
import csv,os,hashlib,time,stat,sys,shutil,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
src=Path('C:/Polyana')
out=Path('C:/Polyana_5.9')
audit=out/'_audit'
if Path(__file__).resolve().parent!=audit or any(x.resolve()!=x or x.is_junction() for x in [src,out,audit]):
    raise SystemExit('Unexpected root')
with (audit/'C.csv').open(encoding='utf-8-sig',newline='') as f:
    files=[(p,int(s),int(t)) for p,s,t,k in list(csv.reader(f,delimiter=';'))[1:]]
if len(files)!=155734 or len({p.casefold() for p,s,t in files})!=len(files):raise ValueError('Snapshot mismatch')
if shutil.disk_usage(out).free<sum(s for p,s,t in files)+10*2**30:raise ValueError('Insufficient space')
expected={p:(s,t) for p,s,t in files}
dirs=set()
for p,s,t in files:
    if any(x in ('','..','.') or x.endswith(('.', ' ')) for x in p.split('/')) or '\\' in p or ':' in p or p.lower().startswith(('_audit/','harness/_keys/','harness/_source/')):raise ValueError(p)
    d=Path(p).parent
    while d!=Path('.') and d not in dirs:
        dirs.add(d)
        d=d.parent
for d in sorted(dirs,key=lambda x:len(x.parts)):
    if (src/d).lstat().st_file_attributes&1024: raise ValueError(d)
    folder=out/d
    folder.mkdir(exist_ok=True)
    if folder.lstat().st_file_attributes&1024:raise ValueError(d)
def check(path,s,t):
    st=path.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_file_attributes&1024 or st.st_size!=s or int(st.st_mtime)!=t:raise ValueError('changed file')
    return st
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def one(row):
    p,s,t=row
    a=src/p;b=out/p
    try:
        before=check(a,s,t)
        if b.exists():
            st=check(b,s,t)
            if st.st_nlink!=1 or st.st_ino==before.st_ino:raise ValueError('existing shared file')
            sha=digest(a)
        else:
            h=hashlib.sha256()
            with a.open('rb') as i,b.open('xb') as o:
                while chunk:=i.read(1024*1024):
                    h.update(chunk)
                    o.write(chunk)
            sha=h.hexdigest()
            shutil.copystat(a,b,follow_symlinks=False)
        if digest(b)!=sha:raise ValueError('hash mismatch')
        after=check(a,s,t)
        st=check(b,s,t)
        if st.st_nlink!=1 or st.st_ino==after.st_ino or (before.st_mtime_ns,before.st_ino)!=(after.st_mtime_ns,after.st_ino):raise ValueError('source changed or shared file')
        return (p,s,sha,'')
    except Exception as exc:return (p,s,'',str(exc))
total=0
fail=0
start=time.time()
files.sort(key=lambda i:-i[1])
with ThreadPoolExecutor(6) as pool, (audit/'verified.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['Path','Size','SHA256','Error'])
    for offset in range(0,len(files),1500):
        batch=files[offset:offset+1500]
        for p,s,sha,err in pool.map(one,batch):
            if err:
                fail+=1
                print('ERR',p,err,flush=True)
            else:total+=s
            w.writerow([p,s,sha,err])
        f.flush()
        print(offset+len(batch),total,fail,round(time.time()-start,1),flush=True)
if fail:sys.exit(1)
