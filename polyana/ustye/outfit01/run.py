"""Build the common stock first. Fit only after the neutral pattern is available."""

import argparse
from pathlib import Path

from base import RIGS, transfer
from forge import build
from make import make

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("key", choices=list(RIGS))
    p.add_argument("--art", type=Path, default=Path("C:/Polyana/Dolya/art"))
    p.add_argument("--size", choices=["E31", "E31B", "E31C"])
    a = p.parse_args()
    if a.key != "orc_m" and a.size not in (None, "E31"):
        p.error("uncalibrated grip")
    transfer(Path.cwd(), a.folder, a.art)
    build(a.folder / "forge01")
    make(a.folder, a.folder / "pattern", "pattern", a.art)
    make(a.folder, a.folder / a.key, a.key, a.art, size=a.size)
    print("PASS_OK")
