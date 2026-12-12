"""Install only project-owned scripts into the isolated ComfyUI environment."""
from pathlib import Path
import shutil
import subprocess
import sys

source = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
for name in ["cache","logs","samples","input","output","references","tests","tools","custom_nodes/anna_voice"]:
    (root/name).mkdir(parents=True,exist_ok=True)
for path in source.iterdir():
    if path.name=="nodes_voice.py":
        dest=root/"custom_nodes/anna_voice/__init__.py"
    elif path.suffix==".cmd" or path.name=="README.md":
        dest=root/path.name
    elif path.suffix in (".py",".json",".txt",".ps1"):
        dest=root/"tools"/path.name
    else:
        continue
    if path.suffix==".cmd":
        dest.write_bytes(path.read_text().replace("\n","\r\n").encode("ascii"))
    else:
        shutil.copyfile(path,dest)
subprocess.run([sys.executable,str(root/"tools/workflows.py")],check=True)
