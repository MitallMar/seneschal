"""Show the reference and the four unaltered camera renders alongside it."""
from run import Image,root,here,read
from compare import tile
from PIL import ImageDraw,ImageFont
items=read(here.parent/'gear01/items.json')
scores=read(here/'blind.json')
page=Image.new('RGB',(1696,2592),'#191d21')
pen=ImageDraw.Draw(page)
def font(size):return ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',size)
for col,title in enumerate(['Klein · исходник','F · Анфас','L · Влево','B · Оборот','R · Вправо']):
    pen.text((25+331*col,18),title,font=font(24),fill='#98d3c7')
for i,(row,control) in enumerate(zip(items,scores,strict=True),1):
    y=62+(i-1)*359
    d=root/f'case{i}'
    sheet=Image.open(d/'views.png')
    pen.text((25,y),row['name']+'    /    '+control['grade'],font=font(20),fill='#f4d5a5')
    page.paste(Image.open(d/'concept.png').convert('RGB').resize((320,320),Image.Resampling.LANCZOS),(25,y+32))
    for j in range(4):page.paste(tile(sheet,j,320),(25+331*(j+1),y+32))
page.save(root/'pixal.jpg',quality=96,subsampling=0)
page.resize((848,1296),Image.Resampling.LANCZOS).save(root/'preview.jpg',quality=95,subsampling=0)
