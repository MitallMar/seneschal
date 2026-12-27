"""Local content-addressed execution. A receipt is trusted only after reading every product."""
import os
from pathlib import Path
import platform
import shutil
import stat
import sys
import time
import uuid
from .io_core import SRC, require, read, write, key, sha, inside


def inventory(folder):
    files={}
    require(folder.is_dir() and not folder.is_symlink(),"missing output tree")
    for p in sorted(folder.rglob("*")):
        require(not p.is_symlink() and not (getattr(p.lstat(),"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT),
                "link inside output")
        if p.is_file():
            files[p.relative_to(folder).as_posix()]=sha(p)
    return files


def fingerprint(files):
    return {f:sha(SRC/f) for f in files}


class Entry:
    def __init__(self, path, receipt):
        self.path=path
        self.receipt=receipt
        self.value=receipt["result"]
        self.id=key(receipt)

    def verify(self):
        require(inventory(self.path)==self.receipt["outputs"],f"changed outputs {self.path.name}")


class Store:
    def __init__(self, root, env):
        self.root=root.resolve()
        self.id=uuid.uuid4().hex[:12]
        self.env=env
        self.events=[]
        self.entries=[]
        self.scratch=self.root/"scratch"/self.id
        self.scratch.mkdir(parents=True)
        for folder in ("records","data","runs"):
            (self.root/folder).mkdir(exist_ok=True)

    def entry(self, label, params, depends, files, tools, task):
        then=time.perf_counter()
        request=dict(step=label, inputs=params, parents=[e.id for e in depends],
                     code=fingerprint(["forge/io_core.py","forge/store.py","make.py",*files]),
                     tools={t:self.env[t] for t in ("python",*tools)})
        k=key(request)
        index=self.root/"records"/(k+".json")
        reason="new"
        item=None
        if index.is_file():
            try:
                link=read(index)
                receipt=link["receipt"]
                require(key(receipt)==link["sha256"] and key(receipt["request"])==k,"invalid receipt")
                path=inside(self.root/"data",link["folder"])
                item=Entry(path,receipt)
                item.verify()
                reason="verified"
            except (OSError,ValueError,TypeError,KeyError) as error:
                reason="invalid:"+type(error).__name__
                item=None
        if item is None:
            path=self.root/"data"/(label+"-"+k[:14]+"-"+self.id)
            path.mkdir()
            try:
                result=task(path)
                outputs=inventory(path)
                require(outputs and isinstance(result,dict),"empty stage "+label)
                require(request["code"]==fingerprint(request["code"]),"code changed during "+label)
                receipt=dict(request=request,outputs=outputs,result=result)
                item=Entry(path,receipt)
                pending=index.with_suffix("."+self.id+".tmp")
                write(pending,dict(folder=path.name,receipt=receipt,sha256=item.id))
                os.replace(pending,index)
            except Exception:
                print(f"FAILED {label} · {path}")
                raise
        self.entries.append(item)
        self.events.append(dict(step=label,reason=reason,key=k,folder=item.path.name,sha=item.id,
                                seconds=round(time.perf_counter()-then,3)))
        return item

    def close(self, summary):
        for e in self.entries:
            e.verify()
            require(e.receipt["request"]["code"]==fingerprint(e.receipt["request"]["code"]),
                    "code changed during run")
        write(self.root/"runs"/(self.id+".json"),dict(env=self.env,events=self.events,summary=summary))
        return self.id
