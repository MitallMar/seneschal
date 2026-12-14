"""Сводка проверки v05. Внешний Python с NumPy и Pillow, аргумент — каталог Mill-v05."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

folder = Path(sys.argv[1])
assert folder.name == 'Mill-v05'
lines = ['# Бендзин · аудит 69 мешей', '',
         'Числа в парах даны до и после модификаторов. UV считаются по всем слоям. '
         'Порог площади треугольника 10⁻¹² м² в геометрии и 10⁻¹² в UV. '
         'В последней колонке число углов с нормалью против нормали треугольника.', '']
for version, file in [('v04','before'),('v05','after')]:
    rows = json.loads((folder/(file+'.json')).read_text('utf8'))
    lines.extend(['## '+version, '',
                  '| ID | Грани | Треугольники | Слои UV | Вырожд. UV | Малые △ | Краевые рёбра | Встречные нормали |',
                  '|---|---:|---:|---|---:|---:|---:|---:|'])
    for key, row in rows.items():
        def pair(field):
            return ' / '.join(str(sum(v['collapsed'] for v in m['uv'].values())
                                  if field == 'collapsed' else m[field])
                              for m in (row['base'],row['evaluated']))
        fields = [key,pair('faces'),pair('triangles'),', '.join(row['base']['uv']) or '—',
                  pair('collapsed'),pair('tiny'),pair('boundary'),pair('reversed_corners')]
        lines.append('| '+' | '.join(fields)+' |')
    lines.append('')
lines.extend(['## Сверка', ''])
with np.load(folder/'before.npz') as a, np.load(folder/'after.npz') as b:
    assert set(a.files) == set(b.files)
    delta = np.concatenate([abs(a[k]-b[k]).ravel() for k in a])
    lines.append(f"- UV остальных мешей с модификаторами, {len(delta)} компонент. "
                 f"p50 / p95 / max {np.percentile(delta,[50,95,100])}.")
    assert delta.max() <= 1e-5
for name in ['gate','layout']:
    a,b = [np.asarray(Image.open(folder/(prefix+'-'+name+'.png')),float)
           for prefix in ['original','prepared']]
    diff = abs(a-b)
    lines.append(f'- {name} RGB 8 бит, среднее расхождение {diff.mean():.5f}, максимум {diff.max():g}.')
(folder/'audit.md').write_text('\n'.join(lines)+'\n','utf8')
