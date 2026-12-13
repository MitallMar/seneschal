"""Отбор кадров для ручного просмотра возможных жёлтых строк Unreal."""

from backup import work
import sys, numpy as np
from PIL import Image

files = sorted((work / ("window_" + sys.argv[1])).glob("*.jpg"))
values = []
for path in files:
    a = np.asarray(Image.open(path))
    r, g, b = a[56:430, :1050, :].transpose(2, 0, 1)
    bright = (r > 190) & (g > 175) & (b < 108)
    widths = bright.sum(axis=1)
    values.append((int(widths.max()), int(bright.sum()), path.name))
print(len(files), files[0].name, files[-1].name)
for v in sorted(values, reverse=True)[:6]:
    print(v)
