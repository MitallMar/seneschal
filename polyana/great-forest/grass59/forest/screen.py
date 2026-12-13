"""Верхняя часть активного окна Unreal. Пропускаем кадры при потере фокуса."""

import ctypes as c, ctypes.wintypes as wt, sys, time, datetime
from PIL import ImageGrab
from backup import work

u = c.windll.user32
u.SetProcessDPIAware()
pid = int((work / "pid").read_text())


def region():
    h = u.GetForegroundWindow()
    p = wt.DWORD()
    u.GetWindowThreadProcessId(h, c.byref(p))
    title = c.create_unicode_buffer(256)
    u.GetWindowTextW(h, title, 256)
    if p.value != pid or not title.value.startswith("Polyana"):
        return
    rect = wt.RECT()
    origin = wt.POINT(0, 0)
    if not u.GetClientRect(h, c.byref(rect)) or not u.ClientToScreen(
        h, c.byref(origin)
    ):
        return
    if rect.right < 1400 or rect.bottom < 720:
        return
    return (origin.x + 12, origin.y + 148, origin.x + 1392, origin.y + 700)


if __name__ == "__main__":
    tag = sys.argv[1]
    d = work / ("window_" + tag)
    d.mkdir()
    t = time.monotonic()
    for i in range(500):
        r = region()
        if r:
            im = ImageGrab.grab(bbox=r, all_screens=True)
            if region() == r:
                im.save(
                    d / (datetime.datetime.now().strftime("%H%M%S_%f") + ".jpg"),
                    quality=92,
                )
        if (
            (work / tag / "warm.txt").exists()
            or (work / tag / "error.txt").exists()
            or time.monotonic() - t > 90
            or tag == "check"
        ):
            break
        time.sleep(0.18)
    print(len(list(d.glob("*.jpg"))))
