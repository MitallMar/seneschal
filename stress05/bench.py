import sys, time, subprocess, concurrent.futures, pathlib
root=pathlib.Path(__file__).resolve().parent
exe=sys.argv[1]
n=int(sys.argv[2])
dest=root/sys.argv[3]
dest.mkdir()
workers=min(n,8)
start=time.monotonic()
def run(i):
    log=dest/f"{i}.log"
    result=dest/f"{i}.jsonl"
    a,b=i*n//workers,(i+1)*n//workers
    with log.open("wb") as f:
        subprocess.run([exe,"--headless","--single-threaded-scene","--path",str(root/"dolya-3d"),"--log-file",str(dest/f"{i}.godot.log"),"--script","res://tests/stress.gd","--",str(result),str(a),str(b)],stdout=f,stderr=f,timeout=1800,check=True)
    assert "ERROR" not in log.read_text(encoding="utf8"),log
    assert len(result.read_bytes().splitlines())==b-a,result
with concurrent.futures.ThreadPoolExecutor(workers) as pool:
    list(pool.map(run,range(workers)))
print(time.monotonic()-start,flush=True)
