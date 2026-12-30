"""Plot three unmodified Blender renders on the same scale."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'spitter01'))
from cut import *
def sheet(w):
    names=('Before','Sand','Rust')
    captions=('Первая модель','А   ·   Известняк','Б   ·   Охра')
    for poses,filename in [(('high','rest'),'Compare.png'),(('top','empty'),'CompareTop.png')]:
        size=570;paper=Image.new('RGB',(size*3+80,1296),'#161f21')
        draw=ImageDraw.Draw(paper)
        for j,k in enumerate(names):
            x=22+size*j+size/2+16
            lettering(paper,x,66,captions[j],39,ivory,'georgia','mm')
            if j:draw.line((x-size/2,36,x-size/2,1248),fill='#3a4645',width=1)
            for i,pose in enumerate(poses):
                path=w/k/(pose+'.png')
                meta,_=camera.decode(path)
                orig,_=camera.decode(w/names[0]/(pose+'.png'))
                assert camera.compare(orig,meta)['same_pixel_map']
                im=Image.open(path)
                im.thumbnail((641,641),Image.Resampling.LANCZOS)
                px=int(x-im.width/2)
                py=(65 if not i else 633)
                paper.paste(im,(px,py),im)
        draw.line((44,678,1750,678),fill='#3a4645',width=1)
        paper.save(w/filename)
if __name__=='__main__':sheet(Path(sys.argv[1]))
