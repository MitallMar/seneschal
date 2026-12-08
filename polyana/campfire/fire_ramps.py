# Полянка — рампы огня для материала объёма Niagara Fluids (08.12.2026).
# T_Fire_Blackbody.png — цвет по температуре (чёрный → тёмно-красный → красный → оранжевый → жёлтый → бледный, в линейном
# пространстве, записан в sRGB); T_Fire_TempOpacity.png — непрозрачность по температуре (холодный край прозрачен).
# Запуск: python fire_ramps.py [папка]  (по умолчанию C:\Polyana\Export\Campfire). Импорт и подключение — fire_look.ramps().
import os, sys
import numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else r'C:\Polyana\Export\Campfire'
KEYS = [(0.0, (0, 0, 0)), (0.12, (0.035, 0.002, 0)), (0.30, (0.22, 0.025, 0.0)), (0.50, (0.65, 0.14, 0.01)),
        (0.70, (1.0, 0.38, 0.05)), (0.86, (1.0, 0.66, 0.24)), (1.0, (1.0, 0.9, 0.7))]
W = 256

u = np.linspace(0, 1, W)
xs = [k[0] for k in KEYS]
lin = np.stack([np.interp(u, xs, [k[1][c] for k in KEYS]) for c in range(3)], -1)
srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
os.makedirs(OUT, exist_ok=True)
Image.fromarray((np.repeat(srgb[None], 4, 0) * 255).round().astype(np.uint8)).save(os.path.join(OUT, 'T_Fire_Blackbody.png'))
o = np.clip((u - 0.06) / 0.34, 0, 1)
o = o * o * (3 - 2 * o)
Image.fromarray((np.repeat(o[None, :, None], 4, 0).repeat(3, 2) * 255).astype(np.uint8)).save(os.path.join(OUT, 'T_Fire_TempOpacity.png'))
print('ramps ->', OUT)
