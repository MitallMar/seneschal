
import sys, os, json, time, threading, hashlib, urllib.request, queue
url, dest, statf = sys.argv[1], sys.argv[2], sys.argv[3]
N = 16; PIECE = 32 << 20
tmp = dest + '.fast'
st = {"status": "resolve", "done_mb": 0, "total_mb": None, "speed_mb_s": None, "start": time.strftime("%H:%M:%S")}
def save():
    try:
        with open(statf, 'w') as f: json.dump(st, f)
    except Exception: pass
def resolve():
    req = urllib.request.Request(url, headers={"Range": "bytes=0-0", "User-Agent": "polyana-fastdl"})
    with urllib.request.urlopen(req, timeout=60) as r:
        final = r.geturl(); cr = r.headers.get("Content-Range", "")
        total = int(cr.split("/")[-1]) if "/" in cr else None
        etag = r.headers.get("X-Linked-ETag") or r.headers.get("ETag")
    return final, total, etag
try:
    final, total, etag = resolve()
    st["total_mb"] = round(total / 2**20, 1); st["status"] = "downloading"; save()
    with open(tmp, 'wb') as f: f.truncate(total)
    q = queue.Queue()
    for off in range(0, total, PIECE): q.put((off, min(off + PIECE, total) - 1))
    lock = threading.Lock(); done = [0]; err = []; furl = [final]
    def worker():
        fh = open(tmp, 'r+b')
        while True:
            try: a, b = q.get_nowait()
            except queue.Empty: break
            for attempt in range(8):
                try:
                    req = urllib.request.Request(furl[0], headers={"Range": f"bytes={a}-{b}", "User-Agent": "polyana-fastdl"})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        pos = a
                        while True:
                            chunk = r.read(1 << 20)
                            if not chunk: break
                            fh.seek(pos); fh.write(chunk); pos += len(chunk)
                            with lock: done[0] += len(chunk)
                    if pos != b + 1: raise IOError(f"short {pos} != {b+1}")
                    break
                except Exception as e:
                    with lock: done[0] -= max(0, (pos if 'pos' in dir() else a) - a) if False else 0
                    if attempt in (2, 5):
                        try: furl[0] = resolve()[0]
                        except Exception: pass
                    time.sleep(2 + attempt * 2)
            else:
                err.append((a, b))
        fh.close()
    ths = [threading.Thread(target=worker, daemon=True) for _ in range(N)]
    for t in ths: t.start()
    t0 = time.time(); last = (t0, 0)
    while any(t.is_alive() for t in ths):
        time.sleep(3)
        now = time.time(); d = done[0]
        st["done_mb"] = round(d / 2**20, 1)
        st["speed_mb_s"] = round((d - last[1]) / 2**20 / (now - last[0]), 2); last = (now, d)
        st["avg_mb_s"] = round(d / 2**20 / (now - t0), 2); save()
    if err:
        st["status"] = f"error: {len(err)} pieces failed"; save(); sys.exit(1)
    st["status"] = "verifying"; save()
    h = hashlib.sha256()
    with open(tmp, 'rb') as f:
        for blk in iter(lambda: f.read(16 << 20), b''): h.update(blk)
    dig = h.hexdigest(); st["sha256"] = dig; st["etag"] = etag
    ok = etag is None or etag.strip('"').lower() == dig
    if not ok:
        st["status"] = "error: sha256 mismatch"; save(); sys.exit(1)
    if os.path.exists(dest):
        st["status"] = "done (dest already existed, tmp kept)"
    else:
        os.replace(tmp, dest); st["status"] = "done"
    st["end"] = time.strftime("%H:%M:%S"); save()
except Exception as e:
    st["status"] = f"error: {e!r}"; save()
