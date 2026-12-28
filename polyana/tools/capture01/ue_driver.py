"""Run one stage in an already launched temporary FrameLab editor via Epic MCP."""

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
ROOT = Path("C:/Polyana/_work/SeneschalCapture01")
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("stage", choices=["board", "restore"])
cli.add_argument("--pid", type=int, required=True)
args = cli.parse_args()
sys.path.insert(0, "C:/Polyana/Tools/Seneschal")
import ue59

editor = ue59.Editor(ROOT / "FrameLab/FrameLab.uproject", args.pid)
status = editor.status()
if (
    status["level"] != "/Engine/Maps/Entry.Entry"
    or status["playing"]
    or status["pid"] != args.pid
):
    sys.exit("Wrong editor state")
out = ROOT / "Frames" / ("ue01" if args.stage == "board" else "ue02")
if out.exists() or out.resolve() != out:
    sys.exit("Stage already started. Inspect prior result.")
guard = (
    PROJECT / "polyana/codex-skills/packages/unreal-editor-automation/scripts/guard.py"
)
call = f"""
assert level=='/Engine/Maps/Entry.Entry' and not game and not dirty()
guard=runpy.run_path({str(guard)!r})['require_copy']
base=Path({str(ROOT)!r})
guard(base/'Empty/Empty.uproject',base/'FrameLab/FrameLab.uproject','5.9','/Game/FrameLab',['/Game/FrameLab/Markers'])
out=Path({str(out)!r})
"""
if args.stage == "board":
    call += f"""
out.mkdir(exist_ok=False)
runpy.run_path({str(HERE / "ue_board.py")!r})['run'](out)"""
else:
    call += f"""
assert hasattr(u,'_frame_lab') and (base/'Frames/ue01/done.txt').exists()
runpy.run_path({str(HERE / "ue_replay.py")!r})['run'](base/'Frames/ue01',out)"""
print(editor._python(call))
for i in range(90):
    if (out / "failure.txt").exists():
        sys.exit("Failure, inspect failure.txt")
    if (out / "done.txt").exists():
        if len(list(out.glob("*.png.frame.json"))) != 4:
            sys.exit("Partial result")
        print("CAPTURE_OK", out.name)
        break
    time.sleep(1)
else:
    sys.exit("Timeout. Check the stage before retrying.")
