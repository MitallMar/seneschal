"""Blind inspection proof. Only read the sheets and the original item names."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
root=Path('outputs/gear07b')
rows=json.loads(Path('outputs/gear07a/items.json').read_text(encoding='utf-8-sig'))
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
for i,row in enumerate(rows,1):
    d=root/f'case{i}'
    sheet=Image.new('RGB',(1408,1480),'#1b2124')
    draw=ImageDraw.Draw(sheet)
    for n in range(4):
        path=d/f'v{n}/views.png'
        if not path.exists():continue
        draw.text((14,370*n+3),row['name']+'   /   '+('Исходник' if not n else f'Попытка {n}'),font=font,fill='#ebd4a3')
        pic=Image.open(path)
        assert pic.size==(2048,2048)
        for j in range(4):
            x,y=j%2*1024,j//2*1024
            sheet.paste(pic.crop((x,y,x+1024,y+1024)).resize((340,340),Image.Resampling.LANCZOS),(14+348*j,370*n+29))
    sheet.save(d/'blind.jpg',quality=95,subsampling=0)
