"""Временные изменения камеры только в Play. Раздельные серии CSV, VSM и кадров."""

import ctypes, time, traceback

poses = [
    (119.033916, 839.202653, 46.968847, 1.75, -49.228258),
    (250, 1150, 20, -12, 70),
    (420, 1080, 240, -18, -125),
]


def focus():
    p = ctypes.c_ulong()
    api = ctypes.windll.user32
    api.GetWindowThreadProcessId(api.GetForegroundWindow(), ctypes.byref(p))
    return p.value == os.getpid()
