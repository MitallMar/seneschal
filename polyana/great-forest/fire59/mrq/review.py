"""Two separately warmed takes per side. No frame interpolation."""

from pathlib import Path
import subprocess as sp
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parent


def read(name, n):
    with Image.open(root / name / f"Fire.{n:04}.png") as im:
        assert im.size == (1280, 720)
        return im.convert("RGB")


def pipe(name, size):
    return sp.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-n",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-s",
            size,
            "-framerate",
            "30",
            "-i",
            "-",
            "-vf",
            "scale=out_color_matrix=bt709,format=yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "14",
            "-movflags",
            "+faststart",
            str(root / (name + ".mp4")),
        ],
        stdin=sp.PIPE,
    )


def close(proc):
    proc.stdin.close()
    assert proc.wait() == 0


font = ImageFont.truetype("segoeuib.ttf", 27)
small = ImageFont.truetype("segoeui.ttf", 22)


def pair(n, b, slow):
    out = Image.new("RGB", (1696, 800), "#171615")
    d = ImageDraw.Draw(out)
    for x, label, name in [(0, "В проекте", "Control"), (856, "Проба", "Final")]:
        im = read(name + b, n)
        out.paste(im.crop((220, 0, 1060, 720)), (x, 72))
        d.text((x + 22, 15), label, font=font, fill="#ffebcc")
    d.text(
        (816, 22),
        f"Дубль {2 if b else 1}    /    Кадр {n:02}",
        anchor="ra",
        font=small,
        fill="#ccc7bd",
    )
    d.text(
        (1672, 22),
        "Замедление   × 3" if slow else "30 кадров/с",
        anchor="ra",
        font=small,
        fill="#ccc7bd",
    )
    return out


if __name__ == "__main__":
    for name in ["Control", "Final"]:
        p = pipe(name, "1280x720")
        for b in ("", "B"):
            for n in range(45):
                p.stdin.write(read(name + b, n).tobytes())
        close(p)
    p = pipe("Compare", "1696x800")
    for repeats in (1, 3):
        for b in ("", "B"):
            for n in range(45):
                im = pair(n, b, repeats > 1)
                if repeats == 1 and (b, n) in [("", 33), ("B", 20), ("", 15)]:
                    im.save(root / f"Pair{b}{n}.png")
                frame = im.tobytes()
                for _ in range(repeats):
                    p.stdin.write(frame)
    close(p)
    for name, count in [("Control", 90), ("Final", 90), ("Compare", 360)]:
        path = str(root / (name + ".mp4"))
        n = int(
            sp.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-count_frames",
                    "-select_streams",
                    "v",
                    "-show_entries",
                    "stream=nb_read_frames",
                    "-of",
                    "csv=p=0",
                    path,
                ]
            )
        )
        assert n == count
        print(name, n)
