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


def day(kind):
    if kind=="quiet":
        click(434,396)
        assert read()["site"]==0
    if kind in ("quiet","six"):
        click(1380,269)
        assert read()["plan"]==0
    if kind=="auto":
        click(1445,590)
        assert read()["policy"]==1
    if kind!="six":press("PLUS")
    snap()
    r=play()
    if kind=="guard":
        assert r["t"]==2253 and r["stop"].startswith("Предупреждение")
        snap()
        press("Y")
        snap()
        press("TAB")
        press("F5")
        after=play("H")
        assert after["stop"]=="Снова тихо" and not after["lamp"]
        snap()
        press("F9")
        assert read()["t"]==r["t"] and read()["stop"]==r["stop"]
        replay=play("H")
        for field in ("stop","t","hp","goods","report","auto","orders","queue"):
            assert replay[field]==after[field],(field,replay[field],after[field])
        r=replay
    if kind=="six":
        assert r["t"]==2302 and r["stop"].startswith("Предупреждение")
        snap()
        press("Y")
        snap()
        press("TAB")
    if kind=="quiet":
        assert r["stop"]=="Смена окончена" and r["auto"]==1
    first=True
    for _ in range(45):
        if r["outcome"]:break
        reason=r["stop"]
        if reason.startswith("Предупреждение") or reason=="Ближняя угроза":
            if reason.startswith("Предупреждение") and r["signal_m"]>=27:
                r=play("H")
            else:
                issue("B","Q")
                if first:
                    snap()
                    first=False
                r=play()
        elif reason in ("После боя","Снова тихо"):
            if reason=="После боя" and r["t"]<3000:snap()
            r=play("C")
        elif reason in ("Смена окончена","Груз на пределе"):
            snap()
            r=play("V")
        elif reason=="Привал окончен":r=play("Z")
        elif reason=="Ночлег окончен":
            snap()
            r=play("R")
        elif reason=="Нужна перевязка":
            if r["t"]<51000:snap()
            r=play("A")
        elif reason=="Угроза остаётся":r=play("B")
        else:raise AssertionError(r)
    assert r["outcome"]=="Груз доставлен",r
    assert r["page"]=="book" and r["total"]["delivered"]>0
    assert r["total"]["slept"]==28800 and r["total"]["breaks"]==3600
    if kind=="six":assert r["total"]["wounds"] and r["total"]["battles"]
    if kind in ("guard","quiet","auto"):assert r["total"]["battles"]==0
    if kind=="quiet":assert r["total"]["meet"]==0 and r["total"]["auto"]==3
    snap()
    press("I")
    assert read()["page"]=="truth"
    snap()
    print("END",kind,r["t"],r["goods"],r["total"]["battles"],r["total"]["auto"])
    issue("N","ENTER")
    assert read()["phase"]=="ready" and read()["t"]==0 and read()["seed"]==3417


def controls():
    issue("2","P")
    assert read()["place"]=="post"
    click(585,380) # solid central column
    assert read()["place"]=="post"
    click(775,320)
    snap()
    click(770,225)
    assert read()["posts"]==3
    click(1400,474)
    assert read()["Mira"]==0
    click(1365,428)
    assert read()["posts"]==2
    press("D")
    click(745,283)
    click(744,189)
    snap()
    assert read()["posts"]==3
    press("0")
    click(1363,477)
    click(1488,520)
    click(1499,197)
    press("T")
    click(1490,625)
    press("L")
    assert read()["call"]==1 and not read()["rotate"] and read()["route"]==1
    assert read()["precheck"] and read()["sensitive"] and not read()["lamp"]
    press("F5")
    click(1382,272)
    assert read()["posts"]==0
    press("F9")
    assert read()["posts"]==3 and read()["precheck"]
    snap()
    issue("N","3","5","3","0","ENTER")
    assert read()["seed"]==3530 and read()["phase"]=="ready"
    click(647,35)
    assert read()["rate"]==0
    issue("SPACE","SPACE")
    assert read()["paused"]
    press("2")
    click(434,410,True)
    fields=read()
    assert fields["phase"]=="hold" and fields["queue"][1]>0
    # Hold Shift only inside the owned window.
    code=16
    param=1 | (user.MapVirtualKeyW(code,0)<<16)
    send(0x100,code,param)
    time.sleep(.1)
    click(420,448,True)
    send(0x101,code,param|0xC0000000)
    time.sleep(.15)
    assert read()["queue"][1]>fields["queue"][1],read()
    snap()
    press("X")
    assert read()["queue"][1]==0
    press("F")
    assert read()["zoom"]>0
    press("TAB")
    assert read()["zoom"]==0
    press("J")
    assert read()["page"]=="book"
    press("I")
    assert read()["page"]=="book"
    press("ESC")
    press("F1")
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
    elif plan in ("guard","six","quiet","auto"):day(plan)
    elif plan=="controls":controls()
    else:raise ValueError(plan)
finally:
    if handle and owned(handle):send(0x10,0,0)
    status=process.wait(timeout=12)
    print("exit",status)
    assert status==0

trace=log.read_text(encoding="utf-8")
assert "ERROR:" not in trace and "WARNING:" not in trace
print("OK",plan)
