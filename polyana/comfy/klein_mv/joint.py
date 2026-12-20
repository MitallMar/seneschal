"""Alternative test. Ask Klein to draw all four views on one canvas."""
from pathlib import Path
import sys
import json
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build
from check import verify

base = Path(__file__).resolve().parent
build.FRONT = "Seneschal/MV/ustye_style/turn.png"
mode = sys.argv[2] if len(sys.argv)>2 else "sheet"
assert mode in ("sheet", "product")
build.EDIT = (base/f"example/{mode}.txt").read_text(encoding="utf-8").strip()
ui, api = build.klein(8193, "KleinSheet"+mode, True)
save = ui["nodes"][-1]
prefix = "Seneschal/KleinTurn/" + ("Joint" if mode == "sheet" else "Product")
save["widgets_values"][0] = save["widgets_values_named"]["filename_prefix"] = prefix
api[str(save["id"])]["inputs"]["filename_prefix"] = prefix
verify(ui, api)
dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
for suffix, data in [("", ui), ("_api", api)]:
    (dest/f"01_Klein_Edit{suffix}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2),encoding="utf-8")
