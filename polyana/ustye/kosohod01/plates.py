"""Print paired native frames without normalising per-subject bounds."""
from core import *
from PIL import Image,ImageFont,ImageDraw
import shutil,sys
def copy(site):
    for fname in ('index.html','book.css','book.js'):shutil.copyfile(HERE/fname,site/fname)

def plate(work,site):
    src=work/'selected/detail'
    out=site/'Gallery'
    out.mkdir(exist_ok=True)
    for folder in ('close','field','detail'):
        shutil.copytree(work/'selected'/folder,out/folder)
    for f in (work/'plus').glob('*.png'):shutil.copyfile(f,out/'detail'/f.name)
    shutil.copytree(work/'cycles',out/'cycles')
    for key in ('K01','F03'):shutil.copyfile(source(work,key,'art'),out/(key+'.png'))
    for f in ('signal.json','matrix.json'):
        loc=work/('ablate3' if f=='signal.json' else 'selected')
        shutil.copyfile(loc/f,out/f)
    font=Path('C:/Windows/Fonts')
    title=ImageFont.truetype(str(font/'georgia.ttf'),50)
    small=ImageFont.truetype(str(font/'segoeuib.ttf'),22)
    sub=ImageFont.truetype(str(font/'segoeui.ttf'),23)
    paper='#f3e8d4'
    amber='#edb872'
    mist='#b6c5c6'
    dark='#10191d'
    frame=Image.new('RGB',(2020,1520),dark)
    p=ImageDraw.Draw(frame)
    p.text((40,26),'Косоходы',font=title,fill=paper)
    p.text((1980,64),'ДОЛЯ ИСКАТЕЛЯ     /     СТАРЫЕ ОЗЁРА',font=small,fill=amber,anchor='rs')
    for i,heading in enumerate(['Библиотечная модель','Художественная проба']):
        p.text((40+i*976,113),heading,font=small,fill=amber if i else mist)
    for row,(key,name) in enumerate([('K01','Осыпник'),('F03','Перевозчик')]):
        for j,rev in enumerate('OG'):
            pos=(40+j*976,163+row*658)
            im=Image.open(src/f'{key}{rev}-three.png').convert('RGB')
            # Identical orthographic image rectangle for both sides and both forms.
            im=im.crop((70,74,1550,1006)).resize((964,607),Image.Resampling.LANCZOS)
            frame.paste(im,pos)
            p.text((pos[0]+22,pos[1]+18),name if not j else ('Под коркой' if not row else 'Мокрый камень'),font=sub,fill=paper if not j else amber)
        p.line((40,795+row*658,1980,795+row*658),fill='#374850')
    p.text((40,1471),'Godot 4.8     /     те же позы, камера и свет',font=sub,fill=mist)
    p.text((1980,1471),'K01     •     F03',font=small,fill=amber,anchor='ra')
    frame.save(site/'Сравнение.png')
    poster=Image.new('RGB',(1920,1080),dark)
    for j,key in enumerate(('K01','F03')):
        im=Image.open(src/f'{key}G-three.png').convert('RGB')
        poster.paste(im.crop((80,0,1540,1080)).resize((959,710),Image.Resampling.LANCZOS),(961*j,182))
    p=ImageDraw.Draw(poster)
    p.text((60,65),'Осыпник и Перевозчик',font=title,fill=paper)
    p.text((1858,107),'КОСОХОДЫ    /    I ЯРУС',font=small,fill=amber,anchor='rs')
    p.text((60,953),'Клешни, боковой ход, засада и захват ремня',font=ImageFont.truetype(str(font/'segoeui.ttf'),34),fill=mist)
    p.text((1858,1000),'01:02    /    60 кадров в секунду',font=sub,fill=amber,anchor='rs')
    poster.save(out/'poster.jpg',quality=96,subsampling=0)
    copy(site)

if __name__=='__main__':plate(Path(sys.argv[1]),Path(sys.argv[2]))
