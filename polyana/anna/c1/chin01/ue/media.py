"""Run in the local 01UE directory. Keep original screenshots."""

from pathlib import Path
import cv2 as cv, numpy as np, subprocess as sp, sys, json
from PIL import Image, ImageDraw, ImageFont

cv.setNumThreads(3)


def font(size, bold=False):
    return ImageFont.truetype(
        "C:/Windows/Fonts/" + ("seguisb" if bold else "segoeui") + ".ttf", size
    )


def plate(n, h, title):
    p = Image.new("RGB", (2 * n + 4, h + 76), "#101318")
    draw = ImageDraw.Draw(p)
    for i, desc in enumerate(["F6    /    12Г", "F6    /    12Г    +    01Б"]):
        x = i * (n + 4)
        col = "#f3c38a" if i else "#dae1ec"
        draw.text((x + 28, 36), desc, font=font(28, True), anchor="lm", fill=col)
        draw.text((x + n - 28, 36), title, font=font(23), anchor="rm", fill="#acb5c3")
        draw.rectangle((x, 73, x + n - 1, 75), fill=col)
    return cv.cvtColor(np.array(p), cv.COLOR_RGB2BGR)


def pair(p, name, x=383, y=0, width=1280, height=1280):
    h, n = p.shape[0] - 76, p.shape[1] // 2 - 2
    for i, folder in enumerate(("before", "final")):
        a = cv.imread(f"{folder}/{name}.png")
        assert a.shape == (1280, 2046, 3)
        p[76:, i * (n + 4) : i * (n + 4) + n] = cv.resize(
            a[y : y + height, x : x + width], (n, h), interpolation=cv.INTER_AREA
        )
    return p


if "photos" in sys.argv:
    for k, title in [
        ("three", "Три четверти"),
        ("front", "Анфас"),
        ("right", "Профиль"),
        ("under", "Снизу"),
        ("other", "Три четверти  ·  37°"),
        ("side", "Профиль  ·  −90°"),
    ]:
        for tag, lbl in [("rest", "Покой"), ("smile", "Улыбка"), ("talk", "Речь  ·  348")]:
            key = tag + "_" + k
            assert cv.imwrite(
                key + ".png",
                pair(
                    plate(1280, 1280, lbl + "    /    " + title),
                    key,
                    290 if k == "right" else 483 if k == "side" else 383,
                ),
            )
    p = plate(920, 3 * 490 + 8, "Три четверти    /    Контур")
    for i, key in enumerate(["rest_three", "smile_three", "talk_three"]):
        y = 76 + i * 494
        p[y : y + 490] = pair(plate(920, 490, ""), key, 650, 630, 920, 490)[76:]
    assert cv.imwrite("Chin01B.png", p)
if "movie" in sys.argv:
    a, b = [json.loads(Path(s + "/data.json").read_text()) for s in ("before", "final")]
    ref = json.loads(Path("../../Anna_Lips/05/film1/data.json").read_text())
    assert len(a) == len(b) == 434 and all(
        x["name"] == y["name"] and x["elf"] == y["elf"] == y["chin"] == 1 and x["chin"] == 0
        for x, y in zip(a, b)
    )
    speech = [x for x in b if x["name"].startswith("speak")]
    assert len(speech) == len(ref) == 406

    def diff(a, b, keys):
        return {
            k: float(np.max(abs(np.array([x[k] for x in a]) - np.array([x[k] for x in b]))))
            for k in keys
        }

    print("control", diff(a, b, set(a[0]) - {"name", "chin"}), flush=True)
    print("speech", diff(speech, ref, set(ref[0]) - {"name", "t"}), flush=True)
    p = plate(960, 960, "Речь 1А    /    Три четверти")
    enc = sp.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-n",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            "1924x1036",
            "-r",
            "30",
            "-i",
            "-",
            "-i",
            "../../Anna_Lips/02/Voice.wav",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "5",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "Anna_F6_Chin01B.mp4",
        ],
        stdin=sp.PIPE,
    )
    for i in range(406):
        assert speech[i]["name"] == f"speak{i:03}"
        enc.stdin.write(pair(p, speech[i]["name"], 475).tobytes())
    enc.stdin.close()
    assert enc.wait() == 0

if "light" in sys.argv:
    p = plate(860, 3 * 420 + 8, "Вид снизу    /    Диагностика")
    for i, tag in enumerate(["fill", "noGrooms", "lighting"]):
        for j, k in enumerate(["controlLight", "withChinSoft"]):
            y = 76 + i * 424
            x = j * 864
            p[y : y + 420, x : x + 860] = cv.imread(f"lab/{k}/{tag}.png")[552:972, 590:1450]
    assert cv.imwrite("Under_check.png", p)
