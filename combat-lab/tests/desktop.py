"""Run exported combat lab with ordinary window messages sent only to its own HWND."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess
import sys
import time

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
    code = ord(k) if len(k)==1 else {"F9":120,"F2":113,"F3":114,"F4":115,"F5":116,"SPACE":32}[k]
    param = 1 | (user.MapVirtualKeyW(code, 0) << 16)
    send(0x100, code, param)
    time.sleep(.052)
    send(0x101, code, param | 0xC0000000)
    time.sleep(.082)


def click(x,y):
    # Canvas in aspect-preserving mode, including letterbox bars.
    scale = min(width/1440, height/810)
    val = (round(height/2+(y-405)*scale)<<16) | round(width/2+(x-720)*scale)
    send(0x200, 0, val)
    time.sleep(.06)
    send(0x201, 1, val)
    time.sleep(.05)
    send(0x202, 0, val)
    time.sleep(.11)


def snap():
    global serial
    serial += 1
    dest = exe.parent/f"combat-{width}x{height}-{serial:02d}.png"
    prev = dest.stat().st_mtime_ns if dest.exists() else -1
    press("F9")
    for _ in range(60):
        if dest.exists() and dest.stat().st_mtime_ns > prev and dest.stat().st_size>2000:
            print(dest.name, flush=True)
            return
        time.sleep(.08)
    raise RuntimeError("No new screenshot")


exe = Path(sys.argv[1]).resolve(strict=True)
size, plan = sys.argv[2:4]
assert plan in ["battle", "roof", "probe", "quiet"]
log = exe.parent/f"{plan}-{size}.log"
serial = 0
windows = []
handle = None
process = subprocess.Popen([str(exe), "--audio-driver","Dummy","--windowed","--resolution", size,
                            "--log-file",str(log),"--","--frames"],cwd=exe.parent)
try:
    for _ in range(180):
        user.EnumWindows(visit, 0)
        if windows:
            break
        if process.poll() is not None:
            raise RuntimeError("Game exited")
        time.sleep(.1)
    handle,width,height = windows[0]
    print(width,height,flush=True)
    time.sleep(2)
    snap()
    if plan=="quiet":
        click(594,560)
        press("SPACE")
        time.sleep(3.2)
        click(1119,560)
        time.sleep(5.2)
        snap()
        press("G")
        time.sleep(6.6)
        snap()
        click(1119,560)
        time.sleep(4.5)
        click(594,560)
        time.sleep(5.2)
        press("R")
        time.sleep(3.7)
        snap()
    elif plan=="roof":
        press("F3")
        snap()
        press("F4")
        snap()
        click(1020,690)
        press("SPACE")
        time.sleep(3.9)
        snap()
        click(675,339)
        time.sleep(3.4)
        snap()
        press("D")
        press("SPACE")
        time.sleep(2.65)
        snap()
    else:
        click(1285,345)
        snap()
        press("SPACE")
        time.sleep(2.6)
        snap()
        if plan=="battle":
            press("X")
            press("Q")
            press("E")
            click(832,324)
            press("W")
            click(832,324)
            snap()
            press("SPACE")
            time.sleep(.12)
            snap()
            time.sleep(11)
            snap()
            press("G")
            time.sleep(9.4)
            snap()
            press("R")
            time.sleep(9.5)
            snap()
            press("J")
            snap()
finally:
    if handle and owned(handle):
        send(0x10,0,0)
    status = process.wait(timeout=12)
    print("exit",status)
    assert status == 0

trace = log.read_text(encoding="utf-8")
assert "ERROR:" not in trace
if plan in ("battle", "quiet"):
    assert "Образец доставлен" in trace and '"harm": 0' in trace.splitlines()[-1]
    assert ('"auto": 1' if plan=="battle" else '"auto": 0') in trace.splitlines()[-1]
if plan=="roof":
    assert '"help": 1' in trace.splitlines()[-1] and '"blocked": 2' in trace.splitlines()[-1]
print("OK",plan)
