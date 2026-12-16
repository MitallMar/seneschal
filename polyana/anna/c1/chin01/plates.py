"""Assemble labelled contact sheets from the unmodified Cycles frames."""
from pathlib import Path
import subprocess as sp
from PIL import Image
import numpy as np

names={'F6':'F6   /   Исходник','A':'01А   /   1,6 мм','B':'01Б   /   3,2 мм','C':'01В   /   4,8 мм'}
centres={'three':820,'other':460,'front':640,'side':332,'reverse':948}
def raw(tag,angle):
    return f'raw/{tag}_{angle}.png'

def plate(dest,angles,tags,size,top,width,height):
    args=['ffmpeg','-nostdin','-loglevel','error','-n']
    filters=[]
    rows=[]
    for j,angle in enumerate(angles):
        labels=[]
        for i,k in enumerate(tags):
            args+=['-i',raw(k,angle)]
            num=j*len(tags)+i
            x=max(0,min(1280-width,centres[angle]-width//2))
            f=f'[{num}:v]crop={width}:{height}:{x}:{top},scale={size}:-2:flags=lanczos'
            if j==0:
                f+=(",pad=iw:ih+58:0:58:color=0x1c1c20,drawtext=fontfile='C\\:/Windows/Fonts/segoeui.ttf':"
                    f"text='{names[k]}':x=22:y=13:fontsize=24:fontcolor=0xf5dfbe")
            f+=f',pad=iw+4:ih+4:0:0:color=0x1c1c20[c{num}]'
            filters.append(f)
            labels.append(f'[c{num}]')
        row=f'[r{j}]'
        filters.append(''.join(labels)+f'hstack={len(tags)}'+row)
        rows.append(row)
    if len(rows)>1:
        filters.append(''.join(rows)+f'vstack={len(rows)}[p]')
    sp.run(args+['-filter_complex',';'.join(filters),'-map',rows[0] if len(rows)==1 else '[p]',
                 '-frames:v','1','-update','1',dest+'.png'],check=True)

if __name__=='__main__':
    for angle in centres:
        for tag in names:
            with Image.open(raw(tag,angle)) as im:
                im.load()
                assert im.size==(1280,1280) and im.mode=='RGB'
    def read(tag):return np.array(Image.open(raw(tag,'three')),dtype=float)
    crop=np.s_[983:1100,718:965]
    for tag in ['repeat','A','B','C']:
        diff=np.abs(read(tag)-read('F6'))
        print(tag,'chin MAE',diff[crop].mean(),'full',diff.mean())
    plate('Three',['three'],list(names),476,500,594,662)
    plate('Chin',['three','front','other','side'],list(names),428,828,428,310)
    plate('Portrait',['three'],['F6','B'],780,0,1280,1280)
    plate('Front',['front','other'],list(names),460,374,770,786)
    plate('Profile',['side','reverse'],list(names),460,512,652,652)
