"""One-page before/after proof. Each row uses the same subject and the same view order."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from generate import root,orig,read
rows=read(orig/'items.json')
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
sz=200
page=Image.new('RGB',(sz*8+52,60+len(rows)*(sz+36)),'#151c1c')
draw=ImageDraw.Draw(page)
for side,mode in enumerate(('MV-Adapter · из шести видов','MV-Adapter Beta · четыре вида')):
    off=14+side*(4*sz+24)
    draw.text((off,4),mode,font=font,fill='#ffd2a1')
    for j,title in enumerate(('Анфас','Профиль 1','Оборот','Профиль 2')):
        draw.text((off+j*sz,31),title,font=small,fill='#d4e4dc')
    for i,o in enumerate(rows,1):
        p=(root/'beta4' if side else Path('outputs/gear07a-review'))/f'case{i}/views.png'
        sheet=Image.open(p).convert('RGB')
        y=56+(sz+36)*(i-1)
        draw.text((off,y),o['name'],font=font,fill='#faedda')
        for j in range(4):
            x0,y0=j%2*1024,j//2*1024
            tile=sheet.crop((x0,y0,x0+1024,y0+1024))
            page.paste(tile.resize((sz-5,sz-5),Image.Resampling.LANCZOS),(off+j*sz,y+31))
page.save(root/'comparison.jpg',quality=96,subsampling=0)
