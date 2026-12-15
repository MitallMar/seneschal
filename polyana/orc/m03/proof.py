"""Lay out unretouched Blender renders as contact sheets and verify the MP4."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sheet(name, rows, labels, size=408):
    gap = 4
    W = len(labels) * (size + gap) - gap
    bg = "#1a1918"
    height = int(0.137 * size)
    page = Image.new("RGB", (W, len(rows) * (size + gap) - gap + height), bg)
    font = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", round(size * 0.051))
    draw = ImageDraw.Draw(page)
    for i, label in enumerate(labels):
        draw.text(
            (i * (size + gap) + size // 2, height // 2),
            label,
            fill="#edd4a1" if i == len(labels) - 1 else "#e4e0da",
            font=font,
            anchor="mm",
        )
    for j, row in enumerate(rows):
        for i, k in enumerate(row):
            a = Image.open("frames/" + k + ".png").convert("RGB")
            page.paste(
                a.resize((size, size), Image.Resampling.LANCZOS),
                (i * (size + gap), j * (size + gap) + height),
            )
    page.save(name + ".jpg", quality=96, subsampling=0)


if __name__ == "__main__":
    sheet("M03_B", [["B0", "B40", "B90"]], ["Анфас", "Три четверти", "Профиль"], 620)
    sheet(
        "M03_steps",
        [["step%d_%03d" % (a, i) for i in [0, 25, 50, 75, 100]] for a in [0, 40, 90]],
        ["Smart 1", "25 %", "50 %", "75 %", "B   /   100 %"],
        386,
    )
    sheet("M03_pair", [["step0_000", "step0_100"]], ["Smart 1", "B   /   100 %"], 566)
    sheet(
        "M03_clay",
        [["sculpt%d_%03d" % (a, i) for i in [0, 50, 100]] for a in [0, 40, 90]],
        ["Smart 1", "50 %", "B   /   100 %"],
        475,
    )
    sheet(
        "M03_surface", [["original_maps", "B0"]], ["Исходные карты на форме B", "Материал B"], 600
    )
    sheet(
        "M03_SDF",
        [["without%d" % a, "sculpt%d_100" % a] for a in [0, 40, 90]],
        ["До сглаживания полем", "После сглаживания полем"],
        550,
    )
    sheet(
        "inspect",
        [["B0", "side45", "B90", "side135"], ["side180", "side225", "side270", "side315"]],
        ["0° / 180°", "45° / 225°", "90° / 270°", "135° / 315°"],
        268,
    )

    def frame(n):
        return np.array(Image.open("frames/" + n + ".png")).astype(float)

    print("repeat absolute difference", np.abs(frame("repeat") - frame("step0_000")).max())
    print(
        "SDF max motion in analysis units",
        np.linalg.norm(np.load("target.npy") - np.load("no_sdf.npy"), axis=1).max(),
    )
    if Path("M03_Morph.mp4").is_file():
        import cv2

        video = cv2.VideoCapture("M03_Morph.mp4")
        print("stream", video.get(cv2.CAP_PROP_FPS), video.get(cv2.CAP_PROP_FRAME_WIDTH))
        seq = []
        while True:
            ok, f = video.read()
            if not ok:
                break
            seq.append(cv2.resize(f, (96, 96), interpolation=cv2.INTER_AREA))
        delta = np.mean(abs(np.diff(np.array(seq, dtype="f"), axis=0)), axis=(1, 2, 3))
        print("frames", len(seq), "max transition", delta.max(), "at", delta.argmax() + 1)
        assert (
            delta.max() < 11
            and len(seq) >= 145
            and np.mean(abs(seq[1].astype(float) - seq[85])) > 10
        )
