"""Make a local comparison copy. The rig, pose and cameras remain from Rig01."""
from pathlib import Path
import sys,json,shutil
w,a=map(Path,sys.argv[1:])
old=Path('C:/Polyana/Dolya/art/Rig01')
a.mkdir()
for i in range(43,49):
 d=w/str(i);k=json.loads((d/'inputs.json').read_text())['body']
 p=d/('retry' if (d/'retryHits.json').exists() else 'item')
 shutil.copytree(d/'base',a/k)
 shutil.copytree(p/'coat',a/k/'coat')
 shutil.copyfile(p/'recipe.json',a/k/'recipe.json')
 for file in ['links','retryLinks','hits','retryHits']:
  path=d/(file+'.json')
  if path.exists():shutil.copyfile(path,a/k/path.name)
for f in ['scutes.glb','hunter.glb','index.html']:shutil.copyfile(old/f,a/f)
h=a/'index.html';h.write_text(h.read_text('utf8').replace('14 928 проверок','14 928 проверок итоговой посадки').replace('Примерить в Godot','Примерить в Godot').replace('Риг 01','Проба 03').replace('«Гончая» на шести фигурах','Автопосадка «Гончей» · 03').replace('<body>','<body>').replace('<main>','<main><p>Первый прогон — 5 из 6. На шестой фигуре применён автоматический перенос ремня. Проверка открытой руки, без ручных правок.</p>').replace('[0,2]','[5,2]').replace('human_m/coat/steel.png','frames/saive_m_Bend_3.png'),encoding='utf8')
(a/'frames').mkdir()
