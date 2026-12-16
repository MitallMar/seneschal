"""Prepare reproducible script files only. Copy and verify project and inputs separately."""

from pathlib import Path
import sys, ast

src = Path(__file__).resolve().parent
rig = src.parent / "rig01"
slim = src.parent / "slim01"
w = Path(sys.argv[1]).resolve()
assert (
    w.parent == Path("C:/Polyana/_work")
    and w.name.startswith("Anna_Fit")
    and w.name.isidentifier()
)


def files():
    for name in (
        "start.ps1",
        "mcp.py",
        "traits.py",
        "node.py",
        "quit.py",
        "place.py",
        "check.py",
    ):
        text = (rig / name).read_text(encoding="utf-8-sig")
        yield name, text.replace("Anna_E01", w.name).replace("-AnnaE01", "-AnnaFit01")
    for name in ("install.py", "scene.py"):
        yield name, (src / name).read_text(encoding="utf-8-sig")
    yield "export.py", (slim / "export.py").read_text(encoding="utf-8-sig")
    text = (slim / "mapping.py").read_text(encoding="utf-8-sig")
    yield "mapping.py", text
    mapping = text.replace('"t8/E.npz", "t8/S.npz"', '"t8/S.npz", "a4/T.npz"').replace(
        "_t8.json", "_a4T.json"
    )
    assert "a4/T.npz" in mapping and "_a4T.json" in mapping
    yield "mapa4T.py", mapping


if __name__ == "__main__":
    for name, text in files():
        if name.endswith(".py"):
            ast.parse(text)
        with (w / name).open("x", encoding="utf-8") as f:
            f.write(text)
