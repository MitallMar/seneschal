"""One quick Sculta render from a workshop raw.sculta, without changing the model."""
import argparse
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "manager01/versions"))
from tool_paths import resolve

SCULTA = resolve("Sculta", role="legacy").path
# Approximate swatches from the weapon viewer. No UVs or baked detail in this pass.
PAINT = {
    "Steel": ("9cadb8", .68, .375), "Iron": ("474e59", .56, .47),
    "Edge": ("e9e5d7", .76, .31), "Bronze": ("d29142", .73, .355),
    "Hide": ("8e4533", 0, .59), "Wrap": ("b46738", .04, .51),
    "Wood": ("956131", 0, .62), "Inlay": ("201e1e", .22, .68),
    "Sleeve": ("444c52", 0, .59),
}


def shade(line):
    name, sep, _ = line.partition(" = ")
    if not sep:
        return line
    tag = "Sleeve" if name == "Hide_sleeve" else name.split("_")[0]
    color, metal, rough = PAINT[tag]
    rgb = ",".join(f"{c / 255:.5f}" for c in bytes.fromhex(color))
    return line + f' | mat("{tag}",color=({rgb}),metallic={metal},roughness={rough})'


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("scene", type=Path)
    cli.add_argument("png", type=Path)
    args = cli.parse_args()
    if args.png.exists() or args.png.suffix.lower() != ".png":
        cli.error("Choose a new PNG path")
    start = time.perf_counter()
    scene = "\n".join(map(shade, args.scene.read_text("utf-8-sig").splitlines()))
    subprocess.run(
        [SCULTA, "render", "--scene", "--strict", "--no-fs", "--view", "iso",
         "--size", "768", "--aa", "--out", args.png, "-"],
        input=scene.encode(), stdout=subprocess.PIPE, check=True, timeout=30,
    )
    print(f"{time.perf_counter()-start:.3f} s", args.png)
