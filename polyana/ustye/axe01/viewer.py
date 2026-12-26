"""Adapt the local Three.js inspector and its acceptance probe without changing E31."""
import sys,subprocess
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
from prepare import load,between

def templates():
    for name in ('screen.css','app.js','studio.js','index.html','build.cjs','check.cjs'):
        s=load('view/'+name)
        if name=='app.js':
            s=between(s,'  if(item.slug===','  return item.rev;','')
            s=between(s,"let saved={...current,slug:", "  items.find(i=>i.slug", "let saved={...current,slug:\n")
            s=between(s,'const labels={','function partName',"""const labels={
  haft:'Топорище',tenon:'Шип',key:'Клин',grip:'Обмотка',seam:'Шов',butt:'Торец',heel:'Пятка',
  hone:'Заточка',eye:'Проушина',bit:'Полотно',stop:'Упор',rim:'Кант',peg:'Штифт',mark:'Зарубка',
  stamp:'Клеймо',poll:'Обух',lashing:'Кожаная втулка',tie:'Поясок',root:'Оковка',calyx:'Раструб',
  ring:'Кольцо',bind:'Перевязь',tendril:'Накладка',leaf:'Серп',brow:'Дуга',vein:'Перемычка',
  vine:'Жилка',heart:'Заклёпка',bud:'Заклёпка',spring:'Крепление',spine:'Втулка',splice:'Муфта',
  keel:'Передняя пластина',joint:'Стык',plate:'Вторая пластина',bed:'Основание',counter:'Противовес',
  ear:'Скоба',dog:'Стяжка',pin:'Заклёпка',yoke:'Накладка',seat:'Гнездо',lock:'Оправа',fillet:'Сердечник',
  rear:'Штифт',lip:'Кант',latch:'Уголок'
};
""")
        if name=='studio.js':
            s=between(s,"  if (/^Wood_haft/", "const grey =", """  if(/_haft/.test(name))return v();
  if(/_seam/.test(name))return v(.105,0,0);
  if(/_grip/.test(name))return v(-.105,0,0);
  if(/_heel|_butt|_root/.test(name))return v(0,-.077,0);
  if(/_stop|_rim/.test(name))return v(0,c.y<0?-.033:.038,0);
  if(/_hone/.test(name))return v(-.179,.152,0);
  if(/_leaf|_bit|_keel/.test(name))return v(-.12,.152,0);
  if(/_plate|_joint/.test(name))return v(-.077,.152,0);
  if(/_brow/.test(name))return v(-.066,.222,0);
  if(/_vein|_bed/.test(name))return v(-.043,.133,0);
  if(/_poll|_counter/.test(name))return v(.089,.152,0);
  if(/_eye/.test(name))return v(0,.152,0);
  if(/_key/.test(name))return v(0,.234,0);
  if(/_tenon/.test(name))return v(0,.05,0);
  if(/_spine|_calyx|_lashing|_splice|_spring|_tie|_ring|_bind/.test(name))return v(.096,.037,0);
  if(/_mark|_stamp/.test(name))return v(.143*dz,.055,.185*dz);
  if(/_ear|_dog|_pin|_vine|_heart/.test(name))return v(-.095,.141,.121*dz);
  return v(c.x*.64+.07*dz,c.y*.24,.09*dz);
}
""")
        if name=='build.cjs':
            s=s.replace('^(Steel_|Edge_|Iron_crest)','^(Steel_(bit|plate|keel|eye|leaf|counter)|Iron_(eye|poll)|Edge_hone)')
        if name=='index.html':
            s=s.replace('M2 8V5L5 2H17L22 4V10L17 11H5ZM10 11V22H14V11M7 2V11M17 3V10','M3 2Q0 8 4 15Q7 9 13 10L20 11V5L13 4ZM12 10V22H15V10M12 4V2H15V4')
        for old,new in [('Молоты','Топоры'),('молоты','топоры'),('молота','топора'),('молот','топор'),('E31','E05'),('Железо','Основная'),('Особое','Вторая')]:
            s=s.replace(old,new)
        yield name,s
if __name__=='__main__':
    dest=Path(sys.argv[1])
    out=dest/'source'/'view'
    out.mkdir(parents=True,exist_ok=True)
    for k,s in templates():(out/k).write_text(s,encoding='utf-8',newline='\n')
    subprocess.run(['node',str(out/'build.cjs'),str(dest)],check=True)
