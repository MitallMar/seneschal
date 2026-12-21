"""Generate a fresh local test fixture. Never include the answer in the task."""
import hashlib
import json
from pathlib import Path
import secrets
import sys
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1])
private = root / "verifier"
inputs = root / "trial"
private.mkdir()
inputs.mkdir()
rng = secrets.SystemRandom()
code = "".join(rng.choices("ACDEFGHJKMNPQRTUVWXY23456789", k=8))
colors = dict(red="#e51920", blue="#1438ea", green="#069337", orange="#ff8900", purple="#9022d6")
shapes = ["circle", "square", "triangle", "diamond"]
pairs = list(zip(rng.sample(list(colors), 4), rng.sample(shapes, 4)))
img = Image.new("RGB", (1024, 480), "white")
draw = ImageDraw.Draw(img)
font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 154)
draw.text((512, 122), code, font=font, anchor="mm", fill="black")
for x, (color, shape) in zip(range(140, 900, 248), pairs):
    fill = colors[color]
    rect = (x-75, 265, x+75, 415)
    if shape == "circle":
        draw.ellipse(rect, fill=fill)
    elif shape == "square":
        draw.rectangle(rect, fill=fill)
    elif shape == "triangle":
        draw.polygon([(x, 250), (x-91, 414), (x+91, 414)], fill=fill)
    else:
        draw.polygon([(x, 235), (x-76, 340), (x, 445), (x+76, 340)], fill=fill)
png = inputs / "sample.png"
img.save(png)
with Image.open(png) as decoded:
    assert not decoded.info and decoded.tobytes() == img.tobytes()
tasks = {
    "visual": "Look only at the attached picture in this first message. Return only JSON with code (the exact top line as a string) and shapes (left to right list of [lowercase English color, lowercase English shape] pairs). If the picture is missing, answer NO_IMAGE. No tools, OCR, files or external actions.",
    "text": "No tools or files. Reply with exactly the decimal result of 317 plus 428 and nothing else."
}
for key, task in tasks.items():
    (inputs / (key + ".txt")).write_text(task, encoding="utf-8")
if sys.argv[2:] == ["ask"]:
    task = "Request the test picture yourself using the available tool once. Inspect the returned image visually. Return JSON with code (exact top line as a string), shapes (left to right list of [lowercase English color, lowercase English shape] pairs), and method (briefly how you received it). If no picture is returned, say NO_IMAGE. No OCR or filesystem."
    (inputs / "ask.txt").write_text(task, encoding="utf-8")
else:
    with (inputs / "sample.jpg").open("xb") as f:
        img.save(f, "JPEG", quality=96, subsampling=0)
(inputs / "limits.json").write_text(json.dumps(dict(max_steps=2 if sys.argv[2:] == ["ask"] else 1, timeout_seconds=150, max_output_tokens=2048)))
assert all(code not in str(p) and code.encode() not in p.read_bytes() for p in inputs.iterdir())
answer = json.dumps(dict(code=code, shapes=pairs)).encode()
(private / "expected.json").write_bytes(answer)
print("Commitment", hashlib.sha256(answer).hexdigest())
print("PNG", hashlib.sha256(png.read_bytes()).hexdigest())
