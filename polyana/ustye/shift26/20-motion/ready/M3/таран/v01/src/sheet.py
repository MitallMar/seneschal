"""Contact sheet preserving native pixel-size thumbnails at two nominal game scales."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path(sys.argv[1])
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
large=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',22)
sheet=Image.new('RGB',(1410,1540),'#1c1e1e')
draw=ImageDraw.Draw(sheet)
keys=[('Stand',1,'Стойка'),('Brace',33,'Перенос веса'),('Brace',49,'Упор'),('Ram',9,'Старт'),('Ram',41,'Разгон'),('Ram',81,'Таран'),('Charge',17,'Ход')]
for i,(act,fr,label) in enumerate(keys):
    y=12+i*218
    draw.text((22,y+70),label,font=large,fill='#efcc93')
    draw.text((22,y+102),f'{act}  ·  {(fr-1)/60:.2f} с',font=font,fill='#bcc5bf')
    for j in [0,1]:
        im=Image.open(out/f'{act}_{j}_{fr:02d}.png').convert('RGB')
        sheet.paste(im.resize((205,205),Image.Resampling.LANCZOS),(209+219*j,y))
        for index,px in enumerate([78,35]):
            w=round(4.6*px/1.75)
            x=[674,1111][index]+j*(w+6)
            if index:
                screen=Image.new('RGB',(w,205),'#2d3233')
                screen.paste(im.resize((w,w),Image.Resampling.LANCZOS),(0,(205-w)//2))
            else:screen=im.resize((w,w),Image.Resampling.LANCZOS)
            sheet.paste(screen,(x,y))
            draw.text((x+4,y+4),str(px)+' px',font=font,fill='#f1eddb')
sheet.save(out/'Taran.png')
overview=Image.new('RGB',(1280,960),'#1c1e1e')
for index,(tag,fr) in enumerate([('Stand',1),('Brace',61),('Ram',81)]):
    for col,k in enumerate([0,2,4,5]):
        idx=49 if tag=='Brace' and k==0 else fr
        frame=Image.open(out/f'{tag}_{k}_{idx:02d}.png').convert('RGB').resize((318,318),Image.Resampling.LANCZOS)
        overview.paste(frame,(320*col,320*index))
overview.save(out/'Silhouette.jpg',quality=93)
