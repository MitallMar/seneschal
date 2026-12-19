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
    code = ord(k) if len(k)==1 else {"F9":120,"F1":112,"F11":122,"F5":116,"SPACE":32,"TAB":9,"HOME":36,"COMMA":188,"PERIOD":190,"IN":221,"OUT":219,"ESC":27,"ENTER":13,"PLUS":187,"MINUS":189}[k]
    param = 1 | (user.MapVirtualKeyW(code, 0) << 16) | (0x01000000 if k=="HOME" else 0)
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
    r=until(lambda x:x["paused"] and (x["t"]>before["t"] or x["outcome"]),135)
    record(r)
    return r


def settle():
    until(lambda r:abs(r["camera"][0]-r["target"][0])+abs(r["camera"][1]-r["target"][1])<.2,5)
    time.sleep(.36)


def visit_test():
    snap()
    press("K")
    settle()
    snap()
    press("F")
    r=play()
    assert r["stop"]=="У жилы",r
    settle()
    snap()
    r=play()
    assert r["stop"].startswith("Предупреждение"),r
    settle()
    snap()
    press("J")
    snap()
    press("J")
    r=play("H")
    assert r["stop"]=="Снова тихо",r
    settle()
    snap()
    r=play("C")
    assert r["stop"]=="Ближняя угроза",r
    settle()
    snap()

def day(kind):
    if kind=="quiet":
        issue("N","3","7","5","6","ENTER")
        click(1438,155)
        click(1438,155)
        assert read()["site"]==0 and read()["seed"]==3756
    if kind in ("quiet","six"):
        click(1380,269)
        assert read()["plan"]==0
    if kind=="auto":
        click(1445,540)
        assert read()["policy"]==1
    click(1075,36)
    assert read()["rate"]==4
    snap()
    r=play()
    settle()
    assert r["stop"]=="У жилы",r
    snap()
    if kind=="guard":
        press("K")
        settle()
        snap()
        press("F")
    r=play()
    if kind=="guard":
        assert r["t"]==2266 and r["stop"].startswith("Предупреждение"),r
        settle()
        snap()
        press("F5")
        after=play("H")
        assert after["stop"]=="Снова тихо" and not after["lamp"],after
        settle()
        snap()
        press("F9")
        assert read()["t"]==r["t"] and read()["stop"]==r["stop"]
        replay=play("H")
        for field in ("stop","t","hp","goods","report","auto","orders","queue","positions"):
            assert replay[field]==after[field],(field,replay[field],after[field])
        r=replay
    if kind=="six":
        assert r["t"]==2296 and r["stop"].startswith("Предупреждение"),r
        settle()
        snap()
    if kind=="quiet":
        assert r["stop"]=="Смена окончена" and r["auto"]==2
    first=True
    helped=False
    for _ in range(70):
        if r["outcome"]:break
        reason=r["stop"]
        if reason.startswith("Предупреждение") or reason=="Ближняя угроза":
            if reason.startswith("Предупреждение") and r["signal_m"]>=27:
                r=play("H")
            else:
                if first:
                    settle()
                    snap()
                issue("B","Q")
                if first:
                    before=read()
                    press("SPACE")
                    a=until(lambda v:v["paused"] or v["t"]>=before["t"]+5,9)
                    if not a["paused"]:press("SPACE")
                    r=state()
                    settle()
                    snap()
                    first=False
                    if r["stop"]!="Приказ капитана":continue
                r=play()
        elif reason in ("После боя","Снова тихо"):
            if reason=="После боя" and r["t"]<7000:
                settle()
                snap()
                issue("C","SPACE")
                step=until(lambda v:v["paused"] or v["t"]>r["t"]+56,12)
                if not step["paused"]:press("SPACE")
                r=state()
                settle()
                snap()
                if r["stop"]=="Приказ капитана":r=play()
            else:r=play("C")
        elif reason in ("Смена окончена","Груз на пределе"):
            settle()
            snap()
            r=play("V")
        elif reason=="Привал окончен":r=play("Z")
        elif reason=="Ночлег окончен":
            settle()
            snap()
            r=play("R")
        elif reason=="Нужна перевязка":
            if not helped:
                settle()
                snap()
                helped=True
            r=play("A")
        elif reason=="Угроза остаётся":r=play("B")
        elif reason=="Потеря":r=play()
        else:raise AssertionError(r)
    assert r["outcome"]=="Груз доставлен",r
    assert r["total"]["delivered"]>0
    assert r["total"]["slept"]==28800 and r["total"]["breaks"]==3600
    if kind=="six":assert r["total"]["wounds"] and r["total"]["battles"]
    if kind=="quiet":assert r["total"]["meet"]==0 and r["total"]["auto"]==4
    settle()
    snap()
    press("J")
    assert read()["log"]
    snap()
    assert (folder/"reasons.txt").stat().st_size>100
    print("END",kind,r["t"],r["goods"],r["total"]["skirmishes"],r["total"]["auto"])
    issue("N","ENTER")
    assert read()["phase"]=="ready" and read()["t"]==0

def controls():
    issue("2","P")
    settle()
    assert read()["place"]=="post" and read()["preview"]
    p=read()["post_pixels"][0]
    click(p[0]+22,p[1]+13)
    snap()
    click(p[0]-65,p[1]-45)
    assert read()["posts"]==3,read()
    click(1400,458)
    assert read()["Mira"]==0
    click(1365,418)
    assert read()["posts"]==2
    press("D")
    q=read()["post_pixels"][2]
    click(q[0],q[1])
    click(q[0]-50,q[1]-23)
    snap()
    assert read()["posts"]==3,read()
    press("0")
    click(1363,461)
    click(1488,499)
    click(1499,620)
    press("T")
    click(1490,580)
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
    click(773,35)
    assert read()["rate"]==0
    issue("SPACE","SPACE")
    assert read()["paused"]
    press("2")
    settle()
    click(616,377,True)
    fields=read()
    assert fields["phase"]=="hold" and fields["queue"][1]>0,fields
    code=0xA0
    param=1 | (0x2a<<16)
    send(0x100,code,param)
    time.sleep(.1)
    click(800,351,True)
    send(0x101,code,param|0xC0000000)
    time.sleep(.15)
    assert read()["queue"][1]>fields["queue"][1],read()
    snap()
    press("X")
    assert read()["queue"][1]==0
    press("F")
    settle()
    assert read()["zoom"]>0
    press("J")
    assert read()["log"]
    press("ESC")
    press("F1")
    assert read()["help"]
    snap()

def advance_for(sec):
    r=state()
    t=r["t"]
    press("SPACE")
    step=until(lambda v:v["paused"] or v["t"]>=t+sec,40)
    if not step["paused"]:press("SPACE")
    v=state()
    settle()
    return v


def alarm():
    click(1075,36)
    assert read()["rate"]==4
    r=play()
    settle()
    assert r["stop"]=="У жилы"
    snap()
    press("F")
    issue("TAB","COMMA","IN")
    settle()
    until(lambda t:t["tilt"]==34 and t["azimuth"]==-45)
    snap()
    press("HOME")
    until(lambda t:t["tilt"]==47 and t["azimuth"]==0)
    r=play()
    settle()
    assert r["t"]==2266 and r["stop"].startswith("Предупреждение")
    snap()
    return r


def finish_back(r):
    for attempt in range(18):
        if r["outcome"]:break
        assert r["phase"]=="back",r
        if attempt==0:
            settle()
            snap()
        if r["stop"]=="Нужна перевязка":
            press("R")
        if r["skills"][0]<=r["t"]:press("Q")
        r=play()
    assert r["outcome"]=="Груз доставлен" and r["goods"]>0,r
    return r


def attack():
    alarm()
    r=read()
    assert r["known"] and r["goods"]>0
    q=r["known"][0][1]
    click(*q,True)
    assert read()["phase"]=="fight" and read()["stop"]=="Цель указана",read()
    issue("B","Q")
    r=advance_for(17)
    assert r["phase"]=="fight" and r["known"],r
    issue("TAB","PERIOD","OUT")
    settle()
    snap()
    t=r["t"]
    press("F5")
    press("W")
    assert read()["casts"][1]>t,read()
    a=advance_for(2)
    assert a["skills"][1]>a["t"] and a["arrows"]>0,a
    snap()
    press("F9")
    assert read()["t"]==t
    press("E")
    assert read()["casts"][2]>t,read()
    press("F5")
    a=advance_for(3)
    assert a["skills"][2]>a["t"],a
    snap()
    press("F9")
    assert read()["casts"][2]==t+2
    b=advance_for(a["t"]-t)
    assert a["skills"]==b["skills"] and a["spells"]==b["spells"],(a,b)
    r=play()
    assert r["stop"]=="После боя",r
    settle()
    snap()
    g=r["goods"]
    click(929,36)
    assert read()["rate"]==2
    press("C")
    r=advance_for(96)
    assert r["phase"]=="work" and r["goods"]>g
    issue("F","TAB","COMMA","IN")
    settle()
    snap()
    r=finish_back(play("R"))
    settle()
    snap()


def care():
    alarm()
    r=play("H")
    assert r["stop"]=="Снова тихо"
    r=play("C")
    assert r["stop"]=="Ближняя угроза"
    issue("B","Q")
    r=advance_for(5)
    issue("PERIOD","IN")
    settle()
    snap()
    r=play()
    assert r["stop"]=="После боя" and r["wounds"]>0 and min(r["hp"])>0,r
    snap()
    press("A")
    assert max(read()["aiding"])>=0
    r=advance_for(9)
    snap()
    r=play()
    assert r["stop"]=="Перевязка окончена" and r["bandages"]==3 and r["dressed"]==1,r
    snap()
    press("C")
    r=advance_for(80)
    assert r["goods"]>12000 and r["phase"]=="work"
    snap()
    issue("Q","U","R")
    assert read()["dropped"]==12000 and read()["goods"]>0
    r=finish_back(play())
    assert r["outcome"]=="Груз доставлен" and r["total"]["dressing"]==1,r
    settle()
    snap()


def scout():
    click(1445,154)
    click(1500,619)
    click(1076,35)
    r=play()
    assert r["stop"]=="Конец разведки" and r["goods"]==0,r
    settle()
    snap()
    click(1445,154)
    press("ENTER")
    assert read()["site"]==0 and read()["phase"]=="out"
    r=play()
    assert r["stop"]=="У жилы",r
    settle()
    snap()


def evacuate():
    alarm()
    r=play("H")
    for _ in range(50):
        why=r["stop"]
        if why=="Нужна перевязка":break
        if why in ("Снова тихо","После боя"):r=play("C")
        elif why.startswith("Предупреждение") and r["signal_m"]>=27:r=play("H")
        elif why.startswith("Предупреждение") or why=="Ближняя угроза":
            issue("B","Q")
            r=play()
        elif why in ("Смена окончена","Груз на пределе"):r=play("V")
        elif why=="Привал окончен":r=play("Z")
        else:raise AssertionError(r)
    assert r["stop"]=="Нужна перевязка"
    settle()
    snap()
    issue("R","R")
    r=advance_for(5)
    for _ in range(16):
        if max(r["carriers"])>=0:break
        if r["stop"]=="Ближняя угроза":press("Q")
        r=advance_for(3)
    assert max(r["carriers"])>=0,r
    snap()
    for _ in range(20):
        if r["outcome"]:break
        r=play()
    assert r["outcome"]=="Груз доставлен" and r["total"]["lost"]==0,r
    settle()
    snap()


def pair3530(kind):
    issue("N","3","5","3","0","ENTER")
    if kind=="six3530":click(1380,269)
    assert read()["seed"]==3530 and read()["site"]==1
    click(1075,36)
    r=play()
    assert r["stop"]=="У жилы"
    settle()
    snap()
    r=play()
    assert r["t"]==(3893 if kind=="watch3530" else 9123),r
    settle()
    snap()
    first=True
    for _ in range(75):
        reason=r["stop"]
        if r["outcome"]:break
        if reason.startswith("Предупреждение") or reason=="Ближняя угроза":
            if 9000<r["t"]<9200 and kind=="watch3530":
                settle()
                snap()
            if reason.startswith("Предупреждение") and r["signal_m"]>=27:
                r=play("H")
            else:
                issue("B","Q")
                r=play()
        elif reason in ("После боя","Снова тихо","Перевязка окончена"):
            if first:
                settle()
                snap()
                first=False
            r=play("C")
        elif reason in ("Смена окончена","Груз на пределе"):
            settle()
            snap()
            r=play("V")
        elif reason=="Привал окончен":r=play("Z")
        elif reason=="Ночлег окончен":
            settle()
            snap()
            r=play("R")
        elif reason=="Нужна перевязка":r=play("A")
        elif reason=="Угроза остаётся":r=play("B")
        elif reason=="Потеря":r=play()
        else:raise AssertionError(r)
    assert r["outcome"]=="Груз доставлен" and r["total"]["slept"]==28800,r
    assert r["goods"]==(47739 if kind=="watch3530" else 19000),r
    settle()
    snap()


def manual():
    click(1380,269)
    press("K")
    settle()
    for person,index,dx,dy in [("6",0,-75,-48),("5",1,95,5)]:
        issue(person,"P")
        settle()
        p=read()["post_pixels"][index]
        click(*p)
        click(p[0]+dx,p[1]+dy)
        assert not read()["place"]
    press("0")
    assert read()["posts"]==2
    snap()
    click(1075,36)
    r=play()
    settle()
    snap()
    assert r["jobs"].count("work")==4 and r["jobs"].count("post")==2,r
    for id,point in [(5,(123.75,328.75)),(4,(153.75,356.25))]:
        assert sum((u-v)**2 for u,v in zip(point,r["positions"][id]))<.16
    assert r["plan"]==0 and r["posts"]==2
    r=play()
    assert r["stop"].startswith("Предупреждение") and r["t"]<2296,r
    settle()
    snap()
    r=play("H")
    assert r["stop"]=="Снова тихо",r
    click(928,36)
    press("C")
    advance_for(70)
    click(1500,419)
    r=advance_for(62)
    assert r["jobs"][4:]==["work","work"] and r["jobs"].count("post")==2,r
    press("K")
    settle()
    snap()
    r=finish_back(play("R"))
    assert r["total"]["rotations"]==1
    settle()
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
    elif plan=="attack":attack()
    elif plan=="care":care()
    elif plan=="scout":scout()
    elif plan=="evacuate":evacuate()
    elif plan in ("watch3530","six3530"):pair3530(plan)
    elif plan=="manual":manual()
    else:raise ValueError(plan)
finally:
    if handle and owned(handle):send(0x10,0,0)
    status=process.wait(timeout=12)
    print("exit",status)
    assert status==0

trace=log.read_text(encoding="utf-8")
assert "ERROR:" not in trace and "WARNING:" not in trace
print("OK",plan)
