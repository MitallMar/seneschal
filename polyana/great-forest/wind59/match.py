from paired import paired
from control import run
import time, sys


def ready():
    state = run("""editor()
assert not dirty()
cv=u.SystemLibrary.get_console_variable_float_value
assert cv("t.OverrideFPS")==0 and cv("r.GPUCsvStatsEnabled")==0
assert cv("r.Shadow.Virtual.ResolutionLodBiasDirectional")==-1.5
"ready" """)
    assert state == "ready", state


if __name__ == "__main__":
    for tag, order in [
        (sys.argv[1], "A0,B0,A1,B1,A2,B2,A2"),
        (sys.argv[2], "B0,A0,B1,A1,B2,A2,A2"),
    ]:
        ready()
        paired(tag, order, True)
        time.sleep(3)
    ready()
