"""Local subprocess entry points. Never write into a source tree or the DI catalogue."""

import subprocess

from base import HERE
from equipment.common import BLENDER, require


def call(script, args, log, marker=""):
    cmd = [
        BLENDER,
        "-b",
        "-t",
        "2",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "1",
        "--python",
        HERE / script,
        "--",
        *map(str, args),
    ]
    with log.open("xb") as file:
        p = subprocess.run(
            cmd,
            stdout=file,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=1800,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    content = log.read_text("utf8", errors="replace")
    require(not p.returncode and marker in content, f"{log}: " + content[-700:])
    return content
