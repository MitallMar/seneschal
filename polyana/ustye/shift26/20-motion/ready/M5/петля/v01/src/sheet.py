from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys
out=Path(sys.argv[1])
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
large=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',22)
sheet=Image.new('RGB',(1260,1520),'#1c1e1e')
draw=ImageDraw.Draw(sheet)
keys=[(1,'Покой'),(39,'Раскрытие'),(91,'Перехват'),(104,'Затяжка'),(125,'Смыкание'),(156,'Выход'),(193,'Возврат')]
rows=json.loads((out/'contact.json').read_text())['M5_Loop']
for i,(fr,label) in enumerate(keys):
    y=12+i*214
    draw.text((20,y+48),label,font=large,fill='#efcc93')
    draw.text((20,y+85),f'{(fr-1)/60:.2f} с',font=font,fill='#bcc5bf')
    draw.text((20,y+111),f'Проём  {rows[fr-1]["bore_m"]:.2f} м',font=font,fill='#bcc5bf')
    draw.text((20,y+137),f'Зев  {rows[fr-1]["tip_gap"]:.2f} м',font=font,fill='#bcc5bf')
    for j in [0,1]:
        im=Image.open(out/f'Loop_{j}_{fr:02d}.png').convert('RGB')
        sheet.paste(im.resize((205,205),Image.Resampling.LANCZOS),(209+212*j,y))
        for index,px in enumerate([78,35]):
            w=round(3.63*px/1.75)
            x=[654,1013][index]+j*(w+6)
            screen=Image.new('RGB',(w,205),'#2d3233')
            screen.paste(im.resize((w,w),Image.Resampling.LANCZOS),(0,(205-w)//2))
            sheet.paste(screen,(x,y))
            draw.text((x+4,y+1),str(px)+' px',font=font,fill='#f1eddb')
sheet.save(out/'Loop.png')
overview=Image.new('RGB',(1280,960),'#1c1e1e')
for index,(tag,fr) in enumerate([('Wait',1),('Loop',39),('Loop',125)]):
    for col,k in enumerate([2,4,5,6]):
        frame=Image.open(out/f'{tag}_{k}_{fr:02d}.png').convert('RGB').resize((318,318),Image.Resampling.LANCZOS)
        overview.paste(frame,(320*col,320*index))
overview.save(out/'Silhouette.jpg',quality=93)
