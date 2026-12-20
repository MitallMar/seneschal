"""QA tables, offline image viewer and quantitative checks of finished exports."""
import base64
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from batch import SETS
from mesh_check import check

run = Path(sys.argv[1])
names = dict(zip(SETS, ("Человек", "Страж", "Орк", "Стёганка", "Ранец"), strict=True))
poses = ["front", "side", "back", "other"]
bg = "#242b2e"
font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 23)
labels = ["Рисунок", "Pixal3D", "Tripo"]
stats, frames = {}, {}


def image(key, model, view):
    if model == "ref":
        folder = run / "input/Seneschal/Ustye01" / key
        path, = folder.glob(f"0{poses.index(view)+1}_*.png")
        return Image.open(path).convert("RGB")
    return Image.open(run / "shots" / f"{key}_{model}_{view}.png").convert("RGBA")


def mask(key, model, view):
    if model == "ref":
        p, = (run / "result/Ustye01" / key / "views").glob(f"0{poses.index(view)+1}_*.png")
        im = Image.open(p).convert("L").point(lambda x: 255 if x > 20 else 0)
    else:
        im = image(key, model, view).getchannel("A").point(lambda x: 255 if x > 127 else 0)
    im = im.crop(im.getbbox())
    im = im.resize((round(600 * im.width / im.height), 600), Image.Resampling.NEAREST)
    assert 20 < im.width < 1024
    out = Image.new("L", (1024, 600))
    out.paste(im, ((1024 - im.width)//2, 0))
    return np.asarray(out) > 0


def tile(key, model, view, width, height):
    out = Image.new("RGB", (width, height), bg)
    im = image(key, model, view)
    if model == "ref":
        im.thumbnail((width, height), Image.Resampling.LANCZOS)
        out.paste(im, ((width-im.width)//2, (height-im.height)//2))
    else:
        if width < height:
            dx = round(400 * (1-width/height))
            im = im.crop((dx, 0, 800-dx, 800))
        im = im.resize((width, height), Image.Resampling.LANCZOS)
        out.paste(im, mask=im.getchannel("A"))
    return out


def inline(im):
    f = io.BytesIO()
    im.save(f, "JPEG", quality=94, subsampling=0)
    return "data:image/jpeg;base64," + base64.b64encode(f.getvalue()).decode()


for key in SETS:
    job = json.loads((run / "graphs" / key / "result.json").read_text())
    stats[key] = check(run / "result/Ustye01" / key / job["372"])
    stats[key]["seconds"] = job["seconds"]
    for model in ["pixal","tripo"]:
        log = (run / f"shots/{key}_{model}.log").read_text("utf8")
        assert "DONE "+key in log and "ERROR" not in log and "CrashHandler" not in log
        data = []
        for view in poses:
            a, b = mask(key, "ref", view), mask(key, model, view)
            data.append(round(float((a & b).sum() / (a | b).sum()), 5))
        stats[key][model] = data
        print(key, model, round(np.mean(data)*100, 2), data)
        for p in (run/"shots").glob(f"{key}_{model}_*.png"):
            view = p.stem.split("_")[-1]
            frames[p.stem] = inline(tile(key, model, view, 800, 800))
    for view in poses:
        frames[f"{key}_ref_{view}"] = inline(tile(key, "ref", view, 800, 800))
(run/"stats.json").write_text(json.dumps(stats, indent=2))

for keys, filename, w, h in [(SETS[:3], "people.jpg", 292, 440), (SETS[3:], "gear.jpg", 430, 430)]:
    board = Image.new("RGB", (len(keys)*(w+5), 3*(h+48)), "#111719")
    draw = ImageDraw.Draw(board)
    for j,key in enumerate(keys):
        for i,model in enumerate(["ref","pixal","tripo"]):
            x,y = j*(w+5), i*(h+48)
            tripo = " P2" if key.endswith("_m") else " HD"
            title = names[key]+"  ·  "+labels[i]+(tripo if i==2 else "")
            draw.text((x+10,y+6),title,font=font,fill="#85ddca" if i==1 else "#e2e8ea")
            board.paste(tile(key, model, "front", w,h),(x,y+43))
    board.save(run/filename, quality=95, subsampling=0)

board = Image.new("RGB",(1080,426),"#111719")
draw = ImageDraw.Draw(board)
for j,key in enumerate(SETS):
    draw.text((175+j*180,8),names[key],font=font,fill="#e2e8ea")
    for i,model in enumerate(["pixal","tripo"]):
        draw.text((12,118+i*185), labels[i+1],font=font,fill="#85ddca" if i==0 else "#e2e8ea")
        board.paste(tile(key,model,"game",178,178),(170+j*180,52+i*185))
board.save(run/"distance.png")
for v in ["front","angle","profile","back"]:
    im=Image.open(run/f"fit_{v}.png").convert("RGBA")
    out=Image.new("RGB", im.size, bg)
    out.paste(im,mask=im.getchannel("A"))
    frames["fit_"+v]=inline(out)
html=Path(__file__).with_name("viewer.html").read_text("utf8")
(run/"compare.html").write_text(html.replace("/*DATA*/{}",json.dumps(frames)), "utf8")
