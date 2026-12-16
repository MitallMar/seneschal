from paired import paired
from control import run, work
import time, sys


def ready():
    msg = run(
        (work / "route.py").read_text(encoding="utf-8-sig")
        + """
editor()
assert not dirty() and focus()
cf=u.SystemLibrary.get_console_variable_float_value
assert [cf(k) for k in ("r.Lumen.TraceDistanceScale","r.Shadow.Virtual.ResolutionLodBiasDirectional","t.OverrideFPS","r.GPUCsvStatsEnabled")]==[1,-1.5,0,0]
"ok"
"""
    )
    assert msg == "ok", msg


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        ready()
        if (work / "pause").exists():
            break
        order = "B0,B1,B2,A0,A1,A2"
        if tag.startswith("c"):
            order = "A0,A1,A2,O0,O1,O2,A2"
        print(tag, flush=True)
        paired(tag, order, True)
        time.sleep(3)
    ready()
