"""Local typed stages. A verified product can be reused even when the upstream job changed.
This is the equipment adaptation of the Creatures01 receipt store."""
import hashlib
import json
import os
import platform
import stat
import time
import uuid
from pathlib import Path, PurePosixPath
from base02 import ROOT, WORK, read, save, sha, require

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,
                                     separators=(',',':')).encode()).hexdigest()

def regular(path):
    s=path.lstat()
    require(not path.is_symlink() and not (getattr(s,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
            and (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode)),'linked or special path')
    return path

def inventory(root):
    require(regular(root).is_dir(),'missing folder')
    return {f.relative_to(root).as_posix():sha(f) for f in sorted(root.rglob('*')) if regular(f).is_file()}

def fingerprint(paths):
    return {Path(p).relative_to(ROOT).as_posix():sha(p) for p in paths}

class Product:
    def __init__(self,path,receipt):
        self.path=path
        self.receipt=receipt
        self.hashes=receipt['outputs']
        self.result=receipt['result']
        self.key=digest(receipt['request'])

    def verify(self):
        require(bool(self.hashes) and inventory(self.path)==self.hashes,'missing or modified product')

    def at(self,key):
        require(key in self.hashes,'no slot '+key)
        return self.path/key

class Store:
    def __init__(self,root=WORK/'store'):
        self.root=Path(root).absolute()
        self.id=uuid.uuid4().hex[:12]
        for k in ('index','data','runs'):
            p=self.root/k
            p.mkdir(exist_ok=True,parents=True)
            regular(p)
        self.environment={'python':platform.python_version(),'os':platform.system(),'arch':platform.machine()}
        self.events=[]
        self.entries=[]
        self.start=time.perf_counter()
        self.bin_hashes={}

    def run(self,step,label,inputs,code,task,tools=()):
        before=time.perf_counter()
        tools={p.name:self.executable(p) for p in tools}
        code=(Path(__file__).resolve(),*code)
        files=fingerprint(code)
        request=dict(step=step,version=2,inputs=inputs,code=files,tools=tools,env=self.environment,
                     wrapper=getattr(self,'functions',{}).get(step))
        key=digest(request)
        index=self.root/'index'/(key+'.json')
        reason='new'
        item=None
        if index.exists():
            try:
                card=read(regular(index))
                folder=card['folder']
                require(Path(folder).name==folder and folder.startswith(step+'-'+key[:16]+'-')
                        and ':' not in folder,'bad cache path')
                rec=card['record']
                require(digest(rec)==card['stamp'] and digest(rec['request'])==key,'bad receipt')
                candidate=Product(self.root/'data'/folder,rec)
                candidate.verify()
                item=candidate
                reason='verified'
            except (OSError,ValueError,TypeError,KeyError,AttributeError):
                reason='invalid'
        if item is None:
            dest=self.root/'data'/(step+'-'+key[:16]+'-'+uuid.uuid4().hex[:10])
            dest.mkdir()
            try:
                result=task(dest)
                outputs=inventory(dest)
                require(outputs and isinstance(result,dict),'empty result')
                require(fingerprint(code)==files,'code changed during build')
                rec=dict(request=request,outputs=outputs,result=result)
                item=Product(dest,rec)
                temp=index.with_suffix('.'+self.id+'.tmp')
                save(temp,dict(folder=dest.name,record=rec,stamp=digest(rec)))
                os.replace(temp,index)
            except Exception:
                print('FAILED',step,label,dest,flush=True)
                raise
        self.events.append(dict(step=step,label=label,key=key,folder=item.path.name,reason=reason,
                                seconds=round(time.perf_counter()-before,4)))
        self.entries.append(item)
        return item

    def executable(self,p):
        if p not in self.bin_hashes:self.bin_hashes[p]=sha(p)
        return self.bin_hashes[p]

    def close(self,extra):
        for p in {item.path:item for item in self.entries}.values():
            p.verify()
            files=p.receipt['request']['code']
            require(files==fingerprint(ROOT/k for k in files),'source drift')
        for p,h in self.bin_hashes.items():require(sha(p)==h,'tool changed')
        summary=dict(job=self.id,seconds=round(time.perf_counter()-self.start,2),
                     reused=sum(e['reason']=='verified' for e in self.events),steps=len(self.events),**extra)
        save(self.root/'runs'/(self.id+'.json'),dict(summary=summary,events=self.events))
        return summary
