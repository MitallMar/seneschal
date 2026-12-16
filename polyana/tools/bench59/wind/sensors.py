import subprocess as sp, time
from pathlib import Path

with open("telemetry.csv", "x") as f:
    for _ in range(1800):
        line = (
            sp.check_output(
                [
                    "nvidia-smi",
                    "--query-gpu=temperature.gpu,clocks.gr,clocks.mem,power.draw,utilization.gpu,memory.used",
                    "--format=csv,noheader,nounits",
                ],
                creationflags=sp.CREATE_NO_WINDOW,
            )
            .decode()
            .strip()
        )
        print(time.time(), line, sep=",", file=f, flush=True)
        if Path("grass/rows.json").exists() or Path("grass/error.txt").exists():
            break
        time.sleep(0.42)
