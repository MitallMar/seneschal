"""Local deterministic CPU fit jobs. Each worker has a disjoint list and its own log."""

from pathlib import Path
import sys
import subprocess
import datetime
import json

if __name__ == "__main__":
    root = Path(sys.argv[1]).absolute()
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    assert 1 <= n <= 6
    logs = root / "logs" / datetime.datetime.now().strftime("stock-%m%d-%H%M%S")
    logs.mkdir(parents=True)
    jobs = []
    print(logs, flush=True)
    for i in range(n):
        with (logs / f"{i}.out").open("xb") as out, (logs / f"{i}.err").open("xb") as err:
            p = subprocess.Popen(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-X",
                    "utf8",
                    str(Path(__file__).with_name("stock.py")),
                    str(root),
                    "--split",
                    str(i),
                    str(n),
                ],
                stdout=out,
                stderr=err,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            jobs.append(p)
    codes = [j.wait() for j in jobs]
    (logs / "status.json").write_text(json.dumps(codes))
    print(codes)
    sys.exit(int(any(codes)))
