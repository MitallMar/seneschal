from pathlib import Path
import sys

w = Path(__file__).resolve().parent
sys.path.insert(0, "C:/Polyana/Tools/Bench59")
from run import launch

if (w / "session").exists():
    raise RuntimeError("Use a fresh bench directory")
p, r = launch("pcg")
(w / "session").write_text(r.name)
print(p.wait())
