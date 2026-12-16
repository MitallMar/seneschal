from pathlib import Path
from control import run, work
import time, sys


def verify():
    res = run(
        src
        + """
validate()
assert settings()==[0,-1.5,1]
sub=u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
assert not sub.is_rendering() and len(sub.get_queue().get_jobs())==0
"clean"
"""
    )
    assert res == "clean", res


def wait(tag, end):
    folder = work / tag
    for _ in range(260):
        if (folder / "error.txt").exists():
            raise RuntimeError((folder / "error.txt").read_text())
        if (folder / end).exists():
            time.sleep(4)
            verify()
            print(tag, end, flush=True)
            return
        time.sleep(1)
    raise TimeoutError(tag)


src = (
    "\n".join(
        (work / f"{f}.py").read_text(encoding="utf-8-sig")
        for f in ("qa", "keys", "movie")
    )
    + "\n"
)
for tag in sys.argv[1:]:
    fn = (
        "hotkey"
        if tag.startswith("press")
        else "movie"
        if tag.startswith("film")
        else "test"
    )
    if not (work / tag).exists():
        verify()
        run(src + f"{fn}({tag!r})")
    wait(tag, "done" if fn == "movie" else "ok")
