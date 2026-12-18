"""Prepare an isolated Cavern05 job. Without --run no model is called."""
from build import build
import argparse, io, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
ap=argparse.ArgumentParser()
ap.add_argument("profile",type=Path)
ap.add_argument("--run",type=Path,metavar="TASK_UTF8")
ap.add_argument("--rev",default="HEAD")
args=ap.parse_args()
here=Path(__file__).resolve().parent
repo=here.parents[1]
base=Path("C:/Polyana/Dolya/qa")
base.mkdir(parents=True,exist_ok=True)
root=Path(tempfile.mkdtemp(prefix="Dsh05-",dir=base))
print(root,flush=True)
rev=subprocess.check_output(["git","rev-parse","--verify","--end-of-options",args.rev+"^{commit}"],cwd=repo,text=True).strip()
(root/"source.txt").write_text(rev)
archive=subprocess.check_output(["git","archive","--format=zip",rev,"dolya-3d"],cwd=repo)
with zipfile.ZipFile(io.BytesIO(archive)) as z:
    for folder in ("worker","runner"):
        z.extractall(root/folder)
for file in ("cycle.py","launch.py"): shutil.copyfile(here/file,root/file)
for file in ("hot.gd","speed.gd"):
    shutil.copyfile(here/file,root/"runner/dolya-3d/tests"/file)
shutil.copyfile(here/"check.ps1",root/"runner/check.ps1")
shutil.copyfile(root/"runner/dolya-3d/party/march.gd",root/"approved.gd")
profile=args.profile.read_text(encoding="utf8")
if "DeepSeek-V4.1-Flash-1214:sail-research" not in profile: raise ValueError("Expected Sail profile")
(root/"sail.yml").write_text(profile.replace("reasoningEffort: high","reasoningEffort: medium"),encoding="utf8")
exe=Path("C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe")
with (root/"import.log").open("wb") as stream:
    subprocess.run([exe,"--headless","--path",root/"runner/dolya-3d","--import"],stdout=stream,stderr=stream,check=True)
if not args.run:
    subprocess.run(["pwsh","-NoProfile","-File",root/"runner/check.ps1","-Quick"],cwd=root,check=True)
    sys.exit(0)
task=args.run.read_text(encoding="utf-8-sig").strip()
if not task: raise ValueError("Empty task")
prompt="""Use only read and apply_patch inside this disposable project. No shell, tools outside workspace, git or network. Change only dolya-3d/party/march.gd from func advance downward. Keep logical paths, speed, API, goals, terrain, and team separation >=.72 m. No per-case hacks. Max visual displacement .20 m at 60 Hz. End each edit turn with RUN_TEST and wait for automated Godot feedback (14 then 160 routes). Only after all pass summarize in Russian and finish with REVIEW.\n"""
(root/"task.txt").write_text(prompt+task,encoding="utf8")
for script in ("launch.py","cycle.py"):
    subprocess.run([sys.executable,"-B",root/script,"task"],cwd=root,check=True)
build(root)
