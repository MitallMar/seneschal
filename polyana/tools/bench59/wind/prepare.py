"""Подготовить новый каталог опыта в Bench59, без запуска редактора."""

from pathlib import Path
import shutil, uuid

src = Path(__file__).resolve().parent
polyana = src.parents[2]
work = Path("C:/Polyana/Tools/Bench59/runs") / ("wind-" + uuid.uuid4().hex[:8])
checks = polyana / "great-forest/profiles59/checks"
files = [p for p in src.glob("*.py") if p.name != "prepare.py"]
files.extend(
    [
        src / "check.cjs",
        checks / "control.py",
        checks / "qa.py",
        polyana / "great-forest/skinning59/tele.py",
        polyana / "unreal-scripts/forest59_mcp.py",
        src.parent / "forest/initial.py",
        src.parent / "forest/inspect_trace.py",
    ]
)
assert all(p.is_file() for p in files) and work.parent.is_dir()
work.mkdir()
for p in files:
    shutil.copy2(p, work / p.name)
print(work)
