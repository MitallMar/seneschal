import sys, json, time, subprocess as sp
from launch import root, dst, bench, src
import control

sys.path.insert(0, str(bench))
from client import Client

control.forest.PROJECT = (dst / "Polyana.uproject").as_posix()
pid = int((root / "pid").read_text())


def read(n):
    return (root / n).read_text(encoding="utf-8-sig") + "\n"


qa = read("qa.py").replace(
    "C:/Polyana_Archive_2026-12-14/Unreal/Forest59_1212/Polyana.uproject",
    (src / "Polyana.uproject").as_posix(),
)
init = qa + read("initial.py")


def py(code):
    result = control.run(qa + read("tele.py") + code)
    if "Traceback" in str(result):
        raise RuntimeError(result)
    return result


def client():
    gw = dst / "Saved/PinWright"
    port = int((gw / "gateway-port").read_text())
    lines = (
        sp.check_output(
            ["netstat", "-ano", "-p", "tcp"], creationflags=sp.CREATE_NO_WINDOW
        )
        .decode(errors="replace")
        .splitlines()
    )
    for n in (8000, port):
        owners = {
            int(a[-1])
            for a in map(str.split, lines)
            if len(a) == 5 and a[1].endswith(":" + str(n)) and a[2].endswith(":0")
        }
        assert owners == {pid}, owners
    return Client("PinWright", port, (gw / "gateway-token").read_text().strip())


def pin(c, what):
    t = time.perf_counter()
    resp = json.loads(c.call("call", method="editor." + what, args={}))
    print(what, round(time.perf_counter() - t, 3), str(resp)[:500], flush=True)
    assert "error" not in resp
    return resp


if __name__ == "__main__":
    print(control.run(init))
    pin(client(), "pie_status")
