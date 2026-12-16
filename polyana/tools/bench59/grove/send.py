from pathlib import Path
import sys

w = Path(__file__).resolve().parent
b = Path("C:/Polyana/Tools/Bench59")
sys.path.insert(0, str(b))
from client import connect

token = (w / "session").read_text().strip()
pid = int((b / "runs" / token / "pid").read_text())
pre = f"""import unreal as u,os,json,time,traceback,runpy
from pathlib import Path
assert os.environ["BENCH_ID"]=={token!r} and os.getpid()=={pid}
assert Path(u.Paths.get_project_file_path()).samefile("C:/Polyana/Tools/Seneschal/lab/SeneschalLab.uproject")
assert u.SystemLibrary.get_engine_version().startswith("5.9.0-")
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert ed.get_game_world() is None
assert ed.get_editor_world().get_path_name().startswith("/Temp/Untitled")
work=Path({str(w)!r})
"""
s = sys.argv[1]
if s not in ("measure.py", "walk.py", "reroute.py", "quit"):
    raise ValueError(s)
if s == "quit":
    src = """assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages() and u.SystemLibrary.get_console_variable_int_value("pcg.Cache.Editor.Enabled")==1
assert all(p.get_path_name().startswith("/Temp/Untitled") for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages())
u.SystemLibrary.quit_editor()"""
else:
    src = (w / s).read_text(encoding="utf-8-sig")
if s == "measure.py":
    pre += f"series={sys.argv[2]!r}\n"
print(connect("pcg").py(pre + src))
