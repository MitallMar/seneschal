from remote import *


def send(*scripts, tail=""):
    return py(
        "\n".join(
            (w / (f + ".py")).read_text(encoding="utf-8-sig")
            for f in ("game", *scripts)
        )
        + "\n"
        + tail
    )


def measure(tag, film=False):
    assert tag.isalpha() and not (r / tag).exists()
    send("route", tail=f"run({tag!r},{film!r})")
    for _ in range(500):
        time.sleep(0.5)
        if (r / tag / "error.txt").exists():
            raise RuntimeError((r / tag / "error.txt").read_text())
        if (r / tag / "rows.json").exists():
            return
    raise TimeoutError(tag)


if __name__ == "__main__":
    print(send("spawn", "studio", "setup", "expose"))
    time.sleep(2)
    measure(sys.argv[2])
