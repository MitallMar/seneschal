"""Portable per-ID catalogue, generated only after reopening all packed files."""
from pathlib import Path
import json,sys,html,hashlib
from PIL import Image,ImageChops
dest=Path(sys.argv[1]).resolve()
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def esc(x):return html.escape(x,quote=True)
parts=['''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Устье · Заготовки Blender</title><style>
body{margin:auto;max-width:1260px;padding:2vw;background:#181e20;color:#e3dfd1;font:17px/1.5 "Segoe UI",sans-serif}h1,h2{font:normal 2.2em Georgia;color:#ebd1a2}h1{font-size:3em}h2{margin-bottom:0}section{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}figure{margin:0}img{background:#121719;width:100%}a{color:#e8c48a;margin-right:18px}figure a{margin:0}article{padding:10px 0 25px;border-top:1px solid #6d6551}small{color:#bbbdad}@media(max-width:770px){section{grid-template-columns:1fr 1fr}}
</style><h1>Устье · Заготовки Blender</h1><p>Рабочие модели для ручной правки. Размеры условны. Слева выбранный концепт, затем три кадра GLB из Godot. Каждый кадр открывается в оригинальном размере.</p>''']
log=(dest.parent/"named.log").read_text(encoding="utf-8",errors="replace")
for row in read(dest/"manifest.json"):
    tag=row['asset_id']
    root=dest/tag
    a=read(root/"asset.json")
    assert ("READY "+tag+" ") in log
    assert (root/(tag+".blend")).stat().st_size>10000
    assert hashlib.sha256((root/(tag+".glb")).read_bytes()).hexdigest().upper()==a["mesh"]["sha256"]
    sheet=Image.open(root/"references/approved.png").convert("RGB")
    for i,angle in enumerate(("front","left","back","right")):
        x,y=i%2*1024,i//2*1024
        tile=Image.open(root/f"references/{i+1:02}_{angle}.png").convert("RGB")
        assert not ImageChops.difference(tile,sheet.crop((x,y,x+1024,y+1024))).getbbox()
    parts.append(f'<article><h2>{esc(row["name"])}</h2><small>{tag} · {a["mesh"]["triangles"]:,} треугольников</small><p>{esc(row["review"])}</p><section>')
    def link(path,label):
        assert (root/path).is_file()
        return f'<a href="{tag}/{path}">{label}</a>'
    for path,title in [('references/revised.png' if a['variant']=='rebuild' else 'references/concept.png','Рисунок'),('preview/item_game.png','Игровой ракурс'),('preview/item_rear.png','Сзади'),('preview/item_clay.png','Без материала')]:
        parts.append('<figure>'+link(path,f'<img src="{tag}/{path}" alt="{title}">')+f'<figcaption>{title}</figcaption></figure>')
    parts.append('</section><p>'+link(tag+'.blend','Blender')+link(tag+'.glb','GLB')+link('references/approved.png','Проекции')+link('asset.json','Паспорт')+'</p></article>')
    if "alternative" in a:
        assert "READY "+tag+"_pair " in log
        parts.append('<p>'+link(a['alternative'],'Рекомендую · Blender по двум видам')+link('two_views/preview/item_game.png','Сравнить игровой ракурс')+link('two_views/preview/item_back.png','Сравнить оборот')+'</p>')
parts.append('</html>')
(dest/'index.html').write_text(''.join(parts),encoding='utf-8')
print("Validated",len(read(dest/"manifest.json")),"projects")
