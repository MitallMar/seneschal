"""Report phase boundaries and nearest logged camera sample without claiming render-thread synchrony."""

import json, re, sys
from pathlib import Path

for name in sys.argv[1:]:
    phase = "startup"
    camera = None
    print(Path(name).name)
    for line in (
        Path(name).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    ):
        if "LogPython: S59 " in line:
            event = line.split("LogPython: S59 ")[1]
            if "/film [" in event:
                camera = json.loads(event.split(" ", 1)[1])[2]
            else:
                camera = None
                phase = event.split(" [")[0][:65]
        if re.search(
            r"skinning buffer reached|visible assembly part buffer overflow|VSM.*overflow|Shadow Map.*overflow|RHIResources: Name: Skinning.BoneObjectSpace|Movie Pipeline completed",
            line,
            re.I,
        ):
            print(line[:150], phase, camera)
        if "Movie Pipeline completed" in line:
            phase = "after MRQ"
            camera = None
