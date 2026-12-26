"""Mask in XY plane of the open wing, excluding body. 0.5 mm per pixel."""
from pathlib import Path
from PIL import Image,ImageDraw
import json,sys
d=Path(sys.argv[1])
data=json.loads((d/'wing.json').read_text())
img=Image.new('L',(2000,1100))
canvas=ImageDraw.Draw(img)
v=[(round(x*2000),round(y*2000+460)) for x,y in data['verts']]
for face in data['faces']:canvas.polygon([v[i] for i in face],fill=255)
ar=img.histogram()[255]/4e6
print('projected',ar,'bounds',img.getbbox())
img.save(d/'area.png')
(d/'area.json').write_text(json.dumps(dict(area_m2=ar,bounds_pixels=img.getbbox(),pixels_per_metre=2000)))
