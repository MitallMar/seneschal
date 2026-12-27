import ctypes,runpy,time,statistics,hashlib
from pathlib import Path
import subprocess
rt=runpy.run_path('runner.py') if Path('runner.py').exists() else None
assert ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1),1<<6)
timings={'rt':[],'cpp':[]}
def digest(k):return [hashlib.sha256(Path(f'work/{k}_{a}.bin').read_bytes()).digest() for a in ('fk','ik')]
for t in range(6):
    for k in (['rt','cpp'] if t%2==0 else ['cpp','rt']):
        before=digest(k)
        start=time.perf_counter()
        args=[Path('work','fk_'+k+'.exe').resolve(),'1']
        if rt:code=rt['launch'](args,k+'_wall')
        else:code=subprocess.run(args,cwd='work',capture_output=True).returncode
        timings[k].append(1000*(time.perf_counter()-start))
        assert not code and before==digest(k)
for k,v in timings.items():print(k,statistics.median(v),v)
import json
Path("wall.json").write_text(json.dumps(timings),encoding="utf-8")
