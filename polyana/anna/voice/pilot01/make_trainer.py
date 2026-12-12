"""Recreate the single performance change in a separate Applio training script."""
from pathlib import Path
import sys

folder = Path(sys.argv[1]).resolve() / "rvc/train"
orig = (folder / "train.py").read_text(encoding="utf-8")
old = 'torch.backends.cudnn.benchmark = os.name == "nt"'
if orig.count(old) != 1:
    raise SystemExit("Check Applio revision before applying the pilot change")
content = orig.replace(old, "torch.backends.cudnn.benchmark = False")
target = folder / "anna_train.py"
if target.exists():
    if target.read_text(encoding="utf-8").rstrip() != content.rstrip():
        raise SystemExit("Existing anna_train.py differs. Preserved.")
    print("Training override already matches")
else:
    with target.open("x", encoding="utf-8") as output:
        output.write(content)
