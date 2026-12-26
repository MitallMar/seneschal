from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
import sys
sys.path.insert(0,str(Path(__file__).parent))
from skin import load,save
def rgb(p):
    with Image.open(p) as im:return np.asarray(im.convert('RGB')).astype('f4')
def check(before,after):
    a=load(before/'review/check.json');b=load(after/'review/check.json')
    assert a['clips']==b['clips'] and a['shots']==b['shots'] and a['joints']==b['joints']==25
    assert len(b['shots'])==12
    cams=[i['tag'] for i in b['shots']]
    result={'same_shots':True,'same_positions':True,'median_brightness':{}}
    for key in ['01_high','05_run','07_crawl','08_duck','10_dim','11_game']:
        first,sec=[rgb(p/'review'/(key+'.png')) for p in (before,after)]
        bg=np.median(first[:12,:12].reshape(-1,3),axis=0)
        mask=ndi.binary_erosion(np.linalg.norm(first-bg,axis=2)>12,iterations=3)
        assert mask.mean()>.02 and mask.mean()<.85
        coef=np.array([.2126,.7152,.0722])
        result['median_brightness'][key]=dict(input=float(np.median(first[mask]@coef)),matte=float(np.median(sec[mask]@coef)),background=float(bg@coef),pixels=int(mask.sum()))
    save(after/'comparison.json',result)
    print(result)
    captions=['Общий вид','Морда и скулы','Боковой силуэт','Кожа хвоста','Бег','Торможение','Ползание в полутени','Низкая стойка','Плечо на бегу','Полутень','Вид сверху в полутени','Брюшко']
    for page,indices in [('A',[0,1,2]),('B',[9,10,7]),('C',[4,5,6]),('D',[3,8,11])]:
        w,h=596,416
        out=Image.new('RGB',(22+(w+12)*2,74+(h+56)*3),(24,30,34))
        font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
        head=ImageFont.truetype('C:/Windows/Fonts/seguisb.ttf',28)
        draw=ImageDraw.Draw(out)
        for i,d in enumerate((before,after)):
            x=17+(w+12)*i
            draw.text((x+8,11),['Исходный пигмент','Тёплый пепельный мех'][i],font=head,fill=(229,213,181))
            for j,k in enumerate(indices):
                y=60+(h+56)*j
                with Image.open(d/'review'/(cams[k]+'.png')) as im:
                    assert im.size==(864,602)
                    im.thumbnail((w,h),Image.Resampling.LANCZOS)
                    out.paste(im,(x,y+40))
                if not i:draw.text((x+8,y),captions[k],font=font,fill=(160,181,187))
        out.save(after/('Compare_'+page+'.jpg'),quality=96,subsampling=0)
if __name__=='__main__':check(Path(sys.argv[1]),Path(sys.argv[2]))
