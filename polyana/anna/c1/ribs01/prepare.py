"""Adapt Figure T launchers for a separate, fixed project, with no overwrite."""

from pathlib import Path
import sys

src = Path(__file__).parent
base = Path("C:/Polyana/_work/Anna_T01")
w = base.parent / "Anna_Ribs01"
final = sys.argv[1] == "target"
assert sys.argv[1] in ("stage", "target")
if final:
    w = w / "target"
    w.mkdir()
for name in (
    "start.ps1",
    "mcp.py",
    "traits.py",
    "check_saved.py",
    "play.py",
    "studio.py",
    "quit.py",
):
    text = (base / name).read_text(encoding="utf-8-sig")
    if final:
        text = text.replace(
            "C:/Polyana/_work/Anna_T01/Copy",
            "C:/Polyana/00/03_Codex/Anna_C1/UE59_FigureW",
        )
        text = text.replace('"Curvea4T"}', '"Curvea4T","AnnaFormV","AnnaFormW"}')
        if name == "play.py":
            text = text.replace(
                '("AnnaBustE","Slimt8","Curvea4T")',
                '("AnnaBustE","Slimt8","Curvea4T","AnnaFormV","AnnaFormW")',
            )
    text = (
        text.replace("Anna_T01", "Anna_Ribs01")
        .replace("-AnnaFigureT", "-AnnaRibs01")
        .replace("UE59_Chin01B", "UE59_FigureT")
    )
    with (w / name).open("x", encoding="utf-8") as f:
        f.write(text)
for name in (
    ["session.py"]
    if final
    else ["session.py", "shape.py", "activate.py", "install.py", "save.py"]
):
    with (w / name).open("x", encoding="utf-8") as f:
        f.write((src / name).read_text(encoding="utf-8-sig"))
