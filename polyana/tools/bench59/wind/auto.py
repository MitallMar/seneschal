"""Управление уже загруженным выделенным редактором, запущенным launch.py."""

import subprocess as sp, sys
from pathlib import Path

root = Path(__file__).resolve().parent


def run(*args):
    sp.run([sys.executable, "-B", "-X", "utf8", *args], cwd=root, check=True)


if __name__ == "__main__":
    assert not any(
        (root / k).exists() for k in ("direct", "reverse", "grass", "telemetry.csv")
    )
    run("drive.py")
    sensors = sp.Popen(
        [sys.executable, "-B", "sensors.py"],
        cwd=root,
        creationflags=sp.CREATE_NO_WINDOW,
    )
    try:
        run("series.py", "direct")
        run("series.py", "reverse")
        run("grass.py")
        assert sensors.wait(timeout=15) == 0
    finally:
        if sensors.poll() is None:
            sensors.terminate()
    for file in ("finish", "insights", "scorewind", "effects", "review"):
        run(file + ".py")
    sp.run(["node", "check.cjs"], cwd=root, check=True)
