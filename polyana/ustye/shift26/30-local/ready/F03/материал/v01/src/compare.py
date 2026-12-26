from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from skin import load,save,sha
from PIL import Image,ImageDraw,ImageFont
def compare(target,ds):
    labels=['Исходный пигмент','Влажный сланец','GameAsset 4B · щит']
    rows=['01_high','02_crown','03_under','04_snatch','05_step','06_lamp_left','07_lamp_right','08_hook','09_side']
    captions=['Сверху','Рисунок щита','Под корпусом','Захват · кадр 26','Шаг · кадр 10','Боковой свет слева','Боковой свет справа','Раскрытый крюк','Плечо при остановке']
    stats=[load(d/'review/check.json') for d in ds]
    for s in stats[1:]:
        assert s['clips']==stats[0]['clips'] and s['joints']==stats[0]['joints']
        assert len(s['shots'])==9
        assert s['shots']==stats[0]['shots'],'geometry, time or lighting changed'
    checks={'same_evaluated_vertices':True,'same_cameras_and_lights':True,'same_clips':True,'frames':{q['tag']:q['points'] for q in stats[0]['shots']}}
    for page,indices in [('A',[0,1,2]),('B',[3,4,7]),('C',[5,6,8])]:
        w,h=596,416
        out=Image.new('RGB',(22+(w+12)*len(ds),74+(h+56)*3),(24,30,34))
        font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
        head=ImageFont.truetype('C:/Windows/Fonts/seguisb.ttf',28)
        draw=ImageDraw.Draw(out)
        for i,d in enumerate(ds):
            x=17+(w+12)*i
            draw.text((x+8,11),labels[i],font=head,fill=(229,213,181))
            for j,k in enumerate(indices):
                y=60+(h+56)*j
                with Image.open(d/'review'/(rows[k]+'.png')) as im:
                    assert im.size==(864,602)
                    im.thumbnail((w,h),Image.Resampling.LANCZOS)
                    out.paste(im,(x,y+40))
                if not i:draw.text((x+8,y),captions[k],font=font,fill=(160,181,187))
        out.save(target/('Compare_'+page+'.jpg'),quality=96,subsampling=0)
    save(target/'comparison.json',checks)
    print('MATCH',len(ds),'models, 9 shots')
if __name__=='__main__':compare(Path(sys.argv[1]),[Path(p) for p in sys.argv[2:]])
