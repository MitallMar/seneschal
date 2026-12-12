"""Read-only checks of the local Anna pilot. Run with Anna_Voice Python."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import soundfile as sf

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
v = root / "Anna_Voice"
a = root / "Anna_Applio"
pilot = v / "experiments/Pilot01"
run = a / "Anna01"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check(path, expected):
    if sha(path) != expected:
        raise ValueError(f"Mismatch: {path}")


for rel, expected in read(here / "applio/anna_weights.json")["files"].items():
    check(a / rel, expected)
for rel, expected in read(here / "results/checksums.json").items():
    check(a / "logs/Anna01" / rel, expected)
for rel, expected in read(v / "Pilot01_source.json")["sha256"].items():
    check(v / "experiments" / rel, expected)
    check(v / "Pilot01_inputs" / rel, expected)
for file in read(run / "manifest.json"):
    check(run / "data" / file["file"], file["sha256"])
for rel, expected in read(here / "results/selection.json").items():
    check(run / rel, expected)
for folder in [pilot] + [run / name for name in
                         ("listen", "story", "intonation", "register", "softness", "phrasing")]:
    html = (folder / "Listen.html").read_text(encoding="utf-8-sig")
    for link in re.findall(r'(?:src|href)="([^"]+)"', html):
        if not (folder / link).is_file():
            raise FileNotFoundError(folder / link)
    for script in re.findall(r"<script>(.*?)</script>", html, re.S):
        subprocess.run(["node", "--check", "-"], input=script.encode(), check=True)
    for wav in folder.glob("*.wav"):
        if sf.info(wav).frames <= 0:
            raise ValueError(wav)
    print("OK", folder.name)
for folder, script in [(pilot, "stream/verify_pilot.py"), (a, "applio/verify_story.py")]:
    subprocess.run([sys.executable, here / script], cwd=folder, check=True)
