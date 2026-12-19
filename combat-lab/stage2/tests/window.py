"""Run exported combat lab with ordinary window messages sent only to its own HWND."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess
import sys
import time
import json

user = c.WinDLL("user32", use_last_error=True)
user.SetProcessDPIAware()
callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
user.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
user.GetClientRect.argtypes = [w.HWND, c.POINTER(w.RECT)]


def owned(hwnd):
    pid = w.DWORD()
    user.GetWindowThreadProcessId(hwnd, c.byref(pid))
    return pid.value == process.pid and process.poll() is None


@callback
def visit(hwnd, data):
    if owned(hwnd) and user.IsWindowVisible(hwnd):
        rect = w.RECT()
        user.GetClientRect(hwnd, c.byref(rect))
        if rect.right > 500:
            windows.append((hwnd, rect.right, rect.bottom))
    return True


def send(msg, value, data):
    if not owned(handle):
        raise RuntimeError("Window changed")
    if not user.PostMessageW(handle, msg, value, data):
        raise c.WinError(c.get_last_error())

def press(k):
    code = ord(k) if len(k)==1 else {"F9":120,"F1":112,"F11":122,"F5":116,"SPACE":32,"TAB":9,"ESC":27,"ENTER":13,"PLUS":187,"MINUS":189}[k]
    param = 1 | (user.MapVirtualKeyW(code, 0) << 16)
    send(0x100, code, param)
    time.sleep(.045)
    send(0x101, code, param | 0xC0000000)
    time.sleep(.105)


def click(x,y,right=False):
    scale = min(width/1600, height/900)
    val = (round(height/2+(y-450)*scale)<<16) | round(width/2+(x-800)*scale)
    send(0x200, 0, val)
    time.sleep(.055)
    send(0x204 if right else 0x201, 2 if right else 1, val)
    time.sleep(.055)
    send(0x205 if right else 0x202, 0, val)
    time.sleep(.115)


def read():
    for _ in range(25):
        try:
            return json.loads((folder/"window.json").read_text(encoding="utf-8"))
        except (OSError,ValueError):
            time.sleep(.022)
    raise RuntimeError("Window has not emitted state")


def until(test, timeout=16):
    start=time.monotonic()
    while process.poll() is None and time.monotonic()-start<timeout:
        r=read()
        if test(r):return r
        time.sleep(.03)
    raise RuntimeError(("No expected state",read()))


def state():
    return until(lambda r:r["paused"],30)


def snap():
    global serial
    serial+=1
    press("F11")
    r=until(lambda r:r["frames"]==serial,8)
    assert (folder/f"{serial:02d}.png").stat().st_size>10000
    print(serial,r["phase"],r["t"],r["stop"],r["report"][2],flush=True)
    record(r)


def record(row):
    with (folder/"progress.jsonl").open('a',encoding="utf-8") as f:
        f.write(json.dumps(row,ensure_ascii=False)+"\n")


def issue(*keys):
    for k in keys:press(k)


def play(k=None):
    if k:press(k)
    before=read()
    assert before['paused'],before
    press("SPACE")
    r=until(lambda x:x["paused"] and (x["t"]>before["t"] or x["outcome"]),40)
    record(r)
    return r


def visit_test():
    snap()
    press("F1")
    snap()
    press("ESC")
    press("ENTER")
    r=state()
    assert r['stop'].startswith("Предупреждение"),r
    snap()
    press("F")
    snap()
    press("J")
    snap()
    press("ESC")
    r=play("H")
    assert r['stop']=="Снова тихо",r
    snap()


exe = Path(sys.argv[1]).resolve(strict=True)
size, plan = sys.argv[2:4]
folder=Path(sys.argv[4]).resolve()
folder.mkdir(parents=True,exist_ok=False)
log=folder/"game.log"
serial=0
windows=[]
handle=None
process=subprocess.Popen([str(exe),"--audio-driver","Dummy","--windowed","--resolution",size,
                          "--log-file",str(log),"--","--qa",str(folder)],cwd=exe.parent)
try:
    for _ in range(180):
        user.EnumWindows(visit, 0)
        if windows:break
        if process.poll() is not None:raise RuntimeError("Game exited")
        time.sleep(.1)
    handle,width,height=windows[0]
    print(width,height,flush=True)
    time.sleep(1.15)
    assert read()["phase"]=="ready"
    if plan=="visit":visit_test()
    else:raise ValueError(plan)
finally:
    if handle and owned(handle):send(0x10,0,0)
    status=process.wait(timeout=12)
    print("exit",status)
    assert status==0

trace=log.read_text(encoding="utf-8")
assert "ERROR:" not in trace and "WARNING:" not in trace
print("OK",plan)
