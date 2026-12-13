"""Поиск ярких зелёных участков в области костра на дальнем плане. Без правки кадров."""

from results import work, json
from PIL import Image
import numpy as np


def check(tag):
    records = []
    rows = json.loads((work / tag / "frames.json").read_text())
    for i in range(90, 135):
        assert rows[385 * 2 + 333 + i - 90][9:11] == [2032, 1113]
        with Image.open(work / tag / f"{i:03}.png") as im:
            assert im.size == (2032, 1113)
            region = np.asarray(
                im.crop((943, 497, 1070, 605)).convert("RGB"), dtype=np.int16
            )
        r, g, b = region.transpose(2, 0, 1)
        diff = g - np.maximum(r, b)
        assert np.any(g > 200)
        records.append(
            (
                int(((diff > 20) & (g > 120)).sum()),
                int(diff[g > 200].max()),
                int((g > 200).sum()),
                i,
            )
        )
    print(
        tag,
        "pixels, peak G-max(R,B) if G>200, bright pixels, frame",
        max(records),
        max(records, key=lambda r: r[1]),
    )


if __name__ == "__main__":
    for t in ["before1", "after1", "after2"]:
        check(t)
