from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.spatial import cKDTree
import sys
sys.path.insert(0,str(Path(__file__).parent))
from clay import GLB,render,save,supports
p=Path(sys.argv[1])
d=p.parent
g=GLB(p)
v=g.v
def camera(name,center,az,el,span):
    im,mask=render(v-np.array(center,np.float32),g.n,g.f,az,el,1024,span)
    im.save(d/(name+'.png'))
    return im
items=[
('09_tail',(.02,.07,-.39),146,-34,.59,'Хвост · снизу слева'),
('10_reverse',(-.02,.08,-.39),-146,-20,.59,'Хвост · снизу справа'),
('11_teeth',(0,.087,.313),0,0,.137,'Резцы · спереди'),
('12_teeth_low',(0,.087,.313),19,-32,.153,'Резцы · снизу')]
out=Image.new('RGB',(1400,1490),(27,34,41))
draw=ImageDraw.Draw(out)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
for i,(n,c,a,e,s,l) in enumerate(items):
    pic=camera(n,c,a,e,s)
    x,y=i%2*700,i//2*745
    out.paste(pic.resize((696,696),Image.Resampling.LANCZOS),(x,y+40))
    draw.text((x+15,y+6),l,font=font,fill=(229,213,181))
out.save(d/'details.jpg',quality=95,subsampling=0)
x,h,depth=v.T
foot=v[(depth<-.10)&(depth>-.25)&(x>.05)&(h<.06)]
tail=v[(depth<-.32)&(x>0)&(h<.06)]
dist,ix=cKDTree(foot).query(tail)
support=supports(g.v,g.f,.007)
endpoints=supports(g.v,g.f,.025)
print(len(support),len(endpoints),dist.min())
save(d/'details.json',dict(support_7mm=support,sections_25mm=endpoints,closest_vertices_under_6cm=float(dist.min()),sample_gltf=[foot[ix[dist.argmin()]].tolist(),tail[dist.argmin()].tolist()],cameras=items))
