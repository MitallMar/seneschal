"""Adapt the verified Rig01 launchers to the two explicit projects."""

from pathlib import Path
import sys

rig = Path(__file__).resolve().parents[1] / "wardrobe01/rig01"
w = Path("C:/Polyana/_work/Anna_T01")
project = w / "Copy"
if sys.argv[1] == "target":
    project = Path("C:/Polyana/00/03_Codex/Anna_C1/UE59_FigureT")
    w = w / "target"
else:
    assert sys.argv[1] == "stage"
w.mkdir(exist_ok=True)
for file in ("start.ps1", "mcp.py", "traits.py", "quit.py"):
    text = (rig / file).read_text(encoding="utf-8-sig")
    text = text.replace("$w/Copy", project.as_posix())
    text = text.replace("C:/Polyana/_work/Anna_E01/Copy", project.as_posix())
    text = text.replace("-AnnaE01", "-AnnaFigureT")
    text = text.replace("('Wardrobe',['OutfitC'])", "('Anna/Figure',['ABP_Anna_T'])")
    with (w / file).open("w", encoding="utf-8") as f:
        f.write(text)
