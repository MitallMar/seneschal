from pathlib import Path
import sys, json

work = Path(__file__).parent.resolve()
sys.path.insert(0, str(work))
from control import run

tag = sys.argv[1]
assert tag in ("original", "trial")
code = "\n".join(
    (work / f"{n}.py").read_text(encoding="utf-8-sig")
    for n in ("qa", "state", "survey", "lake")
)
code += f"""
assert ('-BogMaskTrial' in u.SystemLibrary.get_command_line())=={tag == "trial"}
assert guard_water()==json.loads((work/'survey.json').read_text())['initial']
assert params(lake(w))==json.loads((work/'lake.json').read_text())['current']
"""
s = json.loads(run(code + "\n[guard_water(),params(lake(w)),os.getpid()]"))
print(s, flush=True)
(work / f"{tag}_end.json").write_text(json.dumps(s))
try:
    run(code + "\nu.SystemLibrary.quit_editor()")
except RuntimeError as err:
    if "'text': 'Canceled'" not in str(err):
        raise
    print("MCP canceled on quit. Check process exit and the end of the editor log.")
