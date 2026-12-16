"""Собрать скрипты в новом каталоге без запуска редактора."""

from pathlib import Path
import shutil, uuid

src = Path(__file__).resolve().parent
polyana = src.parents[2]
work = Path("C:/Polyana/Tools/Bench59/runs") / ("anna-" + uuid.uuid4().hex[:8])
files = [p for p in src.glob("*.py") if p.name != "prepare.py"]
files.extend(
    [
        polyana / "great-forest/profiles59/checks/control.py",
        polyana / "unreal-scripts/forest59_mcp.py",
    ]
)
assert all(p.is_file() for p in files) and work.parent.is_dir()
work.mkdir()
for p in files:
    shutil.copy2(p, work / p.name)
print(work)
