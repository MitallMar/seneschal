"""Illustrated design, Russian. PDF layout only. All art and game frames come from the project.
Reproduce with Python, ReportLab, ffmpeg and the Windows typefaces given in README.md.
"""
import argparse
import io
import math
import random
import re
import subprocess
from pathlib import Path
from reportlab import rl_config
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

parser = argparse.ArgumentParser()
for name in ['frames', 'art', 'watch', 'out']:
    parser.add_argument('--' + name, type=Path, required=True)
parser.add_argument('--fonts', type=Path, default=Path('C:/Windows/Fonts'))
parser.add_argument('--ffmpeg', default='ffmpeg')
a = parser.parse_args()
rl_config.useA85 = False
for face, name in [('G','georgia'),('B','georgiab'),('I','georgiai'),('S','segoeui'),('D','seguisb')]:
    pdfmetrics.registerFont(TTFont(face, str(a.fonts / (name + '.ttf'))))
X, Y = 1200, 750
pdf = canvas.Canvas(str(a.out), pagesize=(X,Y), pageCompression=1, invariant=True)
pdf.setAuthor('Устье')
pdf.setTitle('Доля искателя. Замысел игры и интерфейс')
pdf.setSubject('Свет для зала. Путь от первой доли до своего отряда. Редакция 01')
pdf.setCreator('Устье / Доля искателя')
pdf.showOutline()
ink, dark, green = '#101b1b', '#0b1213', '#20332d'
paper, cream, brass = '#eddfbf', '#fbf2da', '#d2ae72'
sage, mist, ash = '#abd8c0', '#c4ccc1', '#999e8c'
red, clay, olive = '#ffa38b', '#884329', '#385e50'
line_dark, line_pale = '#516055','#b8a482'
assets, overflow = {}, []
order = []
current = 'start'

def sw(t, size, face='S'):
    return pdfmetrics.stringWidth(t,face,size)

def rect(x,y,w,h,col,op=1):
    pdf.saveState()
    pdf.setFillColor(HexColor(col))
    pdf.setFillAlpha(op)
    pdf.rect(x,Y-y-h,w,h,stroke=0,fill=1)
    pdf.restoreState()

def stroke(x,y,u,v,col=brass,w=1):
    pdf.setStrokeColor(HexColor(col))
    pdf.setLineWidth(w)
    pdf.line(x,Y-y,u,Y-v)

def point(x,y,r,col=brass,fill=True):
    pdf.setStrokeColor(HexColor(col))
    pdf.setFillColor(HexColor(col))
    pdf.setLineWidth(1)
    pdf.circle(x,Y-y,r,stroke=not fill,fill=fill)

def poly(coords,col,fill=True,w=1,op=1):
    pdf.saveState()
    pdf.setFillColor(HexColor(col))
    pdf.setStrokeColor(HexColor(col))
    pdf.setLineWidth(w)
    pdf.setFillAlpha(op)
    pdf.setStrokeAlpha(op)
    p=pdf.beginPath()
    p.moveTo(coords[0][0],Y-coords[0][1])
    for x,y in coords[1:]:
        p.lineTo(x,Y-y)
    if fill: p.close()
    pdf.drawPath(p,stroke=not fill,fill=fill)
    pdf.restoreState()

def diamond(x,y,r,col=brass):
    poly([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],col)

def rule(x,y,u,c=brass):
    stroke(x,y,u,y,c,.65)
    diamond(x,y,2.4,c)
    diamond(u,y,2.4,c)

def seal(x,y,r,col):
    for radius in (r,r*.87):point(x,y,radius,col,False)
    for dx,dy in [(1,0),(0,1),(-1,0),(0,-1)]:diamond(x+dx*r,y+dy*r,r*.108,col)
    for i in [-1,1]:
        a,b=x+i*r*.19,y+i*r*.16
        poly([(a-r*.50,b+r*.48),(a-r*.26,b+.11*r),(a+.47*r,b-.55*r),(a+r*.29,b-.15*r)],col)

def label(t,x,baseline,size=20,col=cream,face='S',anchor=0,w=None,kern=0):
    width=sw(t,size,face)+kern*(len(t)-1)
    x=x-width*anchor
    if (w and width>w+1) or x<-.5 or x+width>X+.5 or baseline>Y-2 or baseline<size*.64:
        overflow.append((current,'width',t,round(width),w))
    pdf.setFillColor(HexColor(col))
    pen=pdf.beginText(x,Y-baseline)
    pen.setFont(face,size)
    pen.setCharSpace(kern)
    pen.textOut(t)
    pen.setCharSpace(0)
    pdf.drawText(pen)
    return width

def caps(t,x,y,size=13,c=brass,anchor=0,w=None):
    return label(t.upper(),x,y,size,c,'D',anchor,w,1.8)

def wrap(t,w,size,font):
    result=[]
    for p in t.split('\n'):
        s=''
        for word in p.split(' '):
            test=(s+' '+word).lstrip()
            if s and sw(test,size,font)>w:
                result.append(s)
                s=word
            else:
                s=test
        result.append(s)
    return result

def body(t,x,y,w,size=20,c=mist,face='S',lead=None,limit=0):
    lead=lead or 1.4*size
    ls=wrap(t,w,size,face)
    if limit and len(ls)>limit:overflow.append((current,'lines',t[:68],len(ls),limit))
    for j,s in enumerate(ls): label(s,x,y+j*lead,size,c,face,w=w)
    return y+len(ls)*lead

def art_file(key):
    if key.startswith('art/'):return a.art/'Рисунки'/(key[4:]+'.png')
    if key.startswith('lab/'):return a.watch/(key[4:]+'.png')
    if key.startswith('town/'):return a.frames.parent.parent/'plates'/(key[5:]+'.png')
    return a.frames/(key+'.png')

def bitmap(key):
    if key not in assets:
        path=art_file(key)
        # PDF image compression only. Keep the full source dimensions. No source file is modified.
        blob=subprocess.check_output([a.ffmpeg,'-loglevel','error','-i',str(path),'-map_metadata','-1',
            '-frames:v','1','-pix_fmt','yuvj444p','-q:v','2','-f','image2pipe','-vcodec','mjpeg','-'])
        assets[key]=ImageReader(io.BytesIO(blob))
    return assets[key]

def photo(key,x,y,w,h,fx=.5,fy=.5,box=None):
    im=bitmap(key)
    iw,ih=im.getSize()
    l,t,u,v=box if box else (0,0,1,1)
    zoom=max(w/(iw*(u-l)),h/(ih*(v-t)))
    dw,dh=zoom*iw,zoom*ih
    pdf.saveState()
    mask=pdf.beginPath()
    mask.rect(x,Y-y-h,w,h)
    pdf.clipPath(mask,stroke=0,fill=0)
    ox=x-dw*l-(dw*(u-l)-w)*fx
    oy=y-dh*t-(dh*(v-t)-h)*fy
    pdf.drawImage(im,ox,Y-oy-dh,dw,dh)
    pdf.restoreState()

def frame(x,y,w,h,color=brass):
    for a0,b0,dx,dy in [(x,y,1,1),(x+w,y,-1,1),(x,y+h,1,-1),(x+w,y+h,-1,-1)]:
        stroke(a0-3*dx,b0-3*dy,a0+dx*18,b0-3*dy,color,1.25)
        stroke(a0-3*dx,b0-3*dy,a0-3*dx,b0+18*dy,color,1.25)

def begin(key,title,bg=ink):
    global current
    current=key
    order.append(key)
    pdf.bookmarkPage(key)
    pdf.addOutlineEntry('%02d   %s'%(len(order),title),key,level=0,closed=False)
    rect(0,0,X,Y,bg)

def link(key,x,y,w,h):
    pdf.linkRect('',key,(x,Y-y-h,x+w,Y-y),relative=0,thickness=0)

def finish(c=brass,footer=True):
    if footer:
        caps('К началу',61,723,11,c)
        link('index',48,699,165,44)
        label('%02d'%len(order),1137,725,14,c,'D',1)
        rule(1041,720,1104,c)
    pdf.showPage()

def strip(title,section):
    caps(section,58,47)
    label(title,56,107,43,cream,'G',w=1090)

def slide(key,section,name,frame_key,note):
    begin(key,name,dark)
    photo(frame_key,98,85,1004,564.75)
    frame(98,85,1004,564.75)
    label(name,97,57,32,cream,'G',w=712)
    caps(section,1102,53,12,brass,1,309)
    label(note,600,690,18.3,mist,'S',.5,1100)
    finish()

def pair(key,sect,title,ka,kb,ha,hb,ta,tb):
    begin(key,title,ink)
    strip(title,sect)
    for i,(pic,head,note) in enumerate([(ka,ha,ta),(kb,hb,tb)]):
        x=58+552*i
        photo(pic,x,150,530,298.125)
        frame(x,150,530,298.125,line_dark)
        label(head,x,504,27,cream,'G',w=520)
        body(note,x,546,502,19.5,mist,'S',28,5)
    finish()

def vignette(x,w,alpha):
    # Nested translucent shapes avoid seams between neighboring PDF rectangles.
    for i in range(168):
        here=alpha*(1-i/168)**1.43
        after=alpha*(1-(i+1)/168)**1.43
        rect(x,0,w*(i+1)/168,Y,dark,(here-after)/(1-after))

def margin_note(title,txt,x,y,w,pale=False):
    col=clay if pale else brass
    caps(title,x,y,13,col,0,w)
    body(txt,x,y+34,w,19.4,ink if pale else mist,'S',26.3,4)

# 01
begin('cover','Доля искателя',dark)
photo('art/wide',0,0,X,Y,fx=.48)
vignette(0,735,.87)
seal(97,96,31,brass)
caps('Устье    /    Пятый прилив',154,102,14,brass,w=533)
label('Доля',59,282,92,cream,'G')
label('искателя',57,369,92,cream,'G')
rule(67,418,265,brass)
body('Кого взять с собой, чем рискнуть и с чем вернуться домой.',68,475,455,30,cream,'I',42,3)
caps('Игровой замысел и интерфейс',69,677,14)
label('Редакция 01    /    19 декабря 2026',69,713,16,mist)
link('index',48,615,560,125)
finish(footer=False)

# 02
begin('index','Как читать эту книгу')
photo('art/faces',0,0,X,265,.5,.22)
rect(0,264,X,3,brass)
label('Капитан одной артели',57,347,43,cream,'G',w=612)
body('Изометрическая RPG с тактической паузой. Первый спуск ты совершаешь по чужому приказу. Став капитаном, решаешь, как вынести раненого и что оставить у воды.',59,399,517,23,cream,'G',33,6)
body('Под рукой карта, инвентарь и лист персонажа. В макете обычный выход от первого осмотра до повторного визита занимает 14 нажатий. Ни одно окно открывать не пришлось.',59,611,510,18.3,mist,'S',25,4)
caps('Перейти к разделу',662,329,13,brass)
for j,(n,key,t) in enumerate([(3,'rope','Два рывка у брода'),(5,'shore','Три окна и местность'),(10,'danger','Караул и бой'),(14,'town','Вечер в Устье'),(17,'again','Зачем идти снова'),(19,'funnel','Профессия на годы'),(21,'scope','Первая общая сборка')]):
    y=376+j*47
    label('%02d'%n,662,y,17,brass,'D')
    label(t,714,y,21,cream,'G',w=396)
    diamond(1124,y-6,3.8,brass)
    stroke(662,y+14,1129,y+14,line_dark,.65)
    link(key,651,y-27,495,44)
finish(footer=False)

# 03
begin('rope','Два рывка у брода',paper)
photo('art/quay',599,0,601,Y,.49,.5)
stroke(596,0,596,Y,clay,1)
caps('Начало     /     Два рывка',58,57,14,clay)
label('Держи канат',56,140,51,ink,'G',w=495)
body('Корзину с углём тянет под настил. Дара дважды дёргает верёвку. Первый приказ капитана ты выполняешь сам.',59,200,464,24,ink,'I',33,5)
margin_note('У брода','Закрепи трос. Он уже у твоего товарища. Если ошибёшься, старшие подхватят корзину.',60,368,465,True)
margin_note('Две зимы спустя','Тот же брод. Теперь ты капитан. Течением сносит Яра и корзину. Ты отвечаешь и за человека, и за обещанный кузнецу уголь.',60,521,461,True)
label('Замысел пролога  /  Рисунок из «Двух зарубок»',58,688,15,olive,'D')
caps('К началу',59,722,11,clay)
link('index',45,702,135,40)
finish(footer=False)

# 04
begin('crew','Три причины спускаться',paper)
caps('Отряд    /    Пример после обучения',59,46,13,clay)
label('У каждого своя причина идти вниз',56,105,43,ink,'G',w=1070)
photo('art/party',54,142,1092,368,.5,0)
# The whole figures are shown on the equipment screen.
for j,(head,txt) in enumerate([
    ('Радан','Страж и капитан. Копит на собственный перевоз вместе с сестрой Ладой.'),
    ('Тала','Узнаёт камни по свету. Мечтает поставить в общем зале ночник, который зажжёт любой.'),
    ('Вея','Держит свет и защиту. Хочет перенять у кузнеца способ оберегать инструмент.')]):
    x=56+j*370
    label(head,x,564,29,ink,'G')
    body(txt,x,601,336,18.7,ink,'S',25,4)
finish(clay)

# 05
slide('shore','Поход    /    Godot 4.8','Сначала смотришь на берег','01-shore',
      'Тала замечает блеск. Можно осмотреть его или уйти с тем, что уже несёшь.')

# 06
slide('chart','Первое окно    /    M','Карта знает столько, сколько капитан','06-map',
      'У воды были сами. О гребне судят по прежнему выходу. Пунктир предупреждает о давности записи.')

# 07
slide('role','Второе окно    /    C','За что ценишь человека','10-tala',
      'В одном месте видны поручение, готовность и личное дело. Нажатие на вещь ведёт прямо к ней.')

# 08
slide('personal','Третье окно    /    I','Что надето на Тале','27-archer',
      'Портрет выбирает владельца. Ранец рядом с портретами возвращает к общему грузу.')

# 09
slide('shared','Тот же инвентарь    /    I','Сколько ещё можно унести','12-finds-pack',
      'Инструмент и припасы заняли своё место до добычи. Фитильки считаются поштучно, руда лежит тюком.')

# 10
slide('danger','Тревога    /    Godot 4.8','Кружник идёт на свет','03-warning',
      'Пост дал время закрыть фонарь. Без предупреждения придётся потратить камень или принять удар.')

# 11
slide('crowd','Примерка    /    10 мест','Когда людей станет больше','39-ten',
      'Проверка плотности. В сцене трое. Ещё семь мест обозначены вещами, чтобы оценить ширину списка.')

# 12
begin('guard','Кого оставить на посту',paper)
caps('Проверка на местности    /    Лаборатория 02Б',61,53,13,clay)
label('У тихой жилы дороже лишние руки',57,120,45,ink,'G',w=1070)
body('Средний доставленный груз за вылазку, кг. На каждом участке те же 24 зерна для каждой расстановки.',61,165,1070,19,ink,'S',26,2)
for i,(label_text,color) in enumerate([('Без постов','#a76a45'),('Один часовой',olive),('Два часовых','#375578')]):
    x=[61,240,432][i]
    rect(x,221,15,15,color)
    label(label_text,x+24,235,17,ink,'D')
for j,(name,values) in enumerate([('Сухая ниша',[63.6,57.2,47.8]),('Развилка',[38.1,49.8,46.1]),('У кладки',[32.8,44.7,45.6])]):
    y=292+j*127
    label(name,60,y,21,ink,'G')
    for k,v in enumerate(values):
        yy=y+12+k*23
        rect(61,yy,v*6.86,14,['#a76a45',olive,'#375578'][k])
        label(('%0.1f'%v).replace('.',','),72+v*6.86,yy+13,16,ink,'D')
photo('lab/guard/04',636,211,509,286.3)
label('Кадр из «Караула у Развилки»',636,527,15.2,olive,'D',w=491)
body('На Развилке с одним часовым вынесли больше, с двумя было меньше ранений. У кладки два поста выиграли по весу за счёт одной вылазки, из которой с одним часовым никто не вернулся.',636,569,506,18.7,ink,'S',26,5)
finish(clay)

# 13
pair('loss','Возвращение    /    Два варианта','Погасить огонь или подставить щит',
     '05-return','33-wound','Есть выбор дороги','Нужно освободить руки',
     'Успели спрятать фонарь. Все трое на ногах. Платить за перевоз или идти гребнем? Мастер закроет заказ в шесть.',
     'Щит принял удар, Радан повредил плечо. Тюк оставляем в сухой нише. Через день или два за ним можно вернуться.')

# 14
slide('town','Поверхность    /    Godot 4.8','Вечер в Устье','16-town',
      'У каждого дела есть адрес. Покупатель у весов, Тала в общем зале, Лада у переправы.')

# 15
begin('share','Сколько на руки',paper)
caps('Крытый ряд    /    Пример расчёта',60,52,13,clay)
label('Как из 48 медяков получаются 6',57,121,44,ink,'G',w=1090)
body('Снарядчик взял связку за 36 медяков, кузнец заплатил 12 за железо. Груз доставлен до шести.',61,166,1080,19,ink,'S',28,2)
photo('15-sale',60,225,618,347.6)
frame(60,225,618,347.6,clay)
label('Теперь можно потратить свою долю.',60,619,22.5,clay,'I')
body('Было 7. Стало 13. За оправу для лампы отдаём 6, за ночь наверху ещё 3. Утром остаётся 4 медяка.',60,655,598,18,ink,'S',26,2)
for i,(head,val) in enumerate([('Вся выручка','48'),('Пошлина владетелю','−8'),('Взнос гильдии','−4'),('Припасы из котла','−8'),('Плата за лодку','−4'),('На четыре доли','24')]):
    y=254+i*50
    label(head,743,y,20,ink,'D' if i in (0,5) else 'S')
    label(val,1130,y,23,clay if i in (1,2,3,4) else olive,'G',1)
    stroke(743,y+13,1130,y+13,line_pale,.7)
body('По доле Радану, Тале, Вее и в общий котёл. Подробность видна по запросу.',743,569,389,20,ink,'G',29,4)
caps('Цены только для макета',744,676,11.6,clay)
finish(clay)

# 16
pair('light','Вечер    /    Утро','С кем успел поговорить',
     '18-evening','20-message','Колпак для ночника','Дорога по воде',
     'Хозяин двора купил огоньки. Если оплатить оправу, Тала закончит лампу и встретит Олеша у стола с картами.',
     'Олеш вернулся по гребню. От Лады можно было узнать другое. Без встречи остаётся самому проверять старый путь.')

# 17
slide('again','Второй выход    /    Godot 4.8','У воды только сваи','23-evidence',
      'Тот же берег. Доски разобрали, кристаллы ещё не выросли. Если оставляли железо, ищите его у зарубки.')

# 18
begin('witness','Свой осмотр и чужое слово',ink)
strip('Кому верить на повороте','Карта капитана    /    Два источника')
for j,(key,name,detail) in enumerate([
    ('21-map-both','Олеш рассказал','Старую дорогу видно под новой пометкой. Стоит проверить настил.'),
    ('32-confirmed','Тала осмотрела','У самой воды стало ясно, что доски сняты. Прежняя запись осталась в книге.')]):
    x=59+554*j
    photo(key,x,142,528,346,box=(.0585,.245,.602,.883))
    frame(x,142,528,346)
    label(name,x,541,28,cream,'G')
    body(detail,x,587,500,20.5,mist,'S',29,3)
rule(61,660,1136,line_dark)
label('На шестом ярусе в двух проверках из 75 пригодился только прежний лист. Дата помогает, но не гарантирует путь.',61,692,16.9,sage,'D',w=1090)
finish()

# 19
begin('funnel','Дорога на глубину',paper)
caps('Масштаб    /    Кампания',60,50,13,clay)
label('Внизу теснее. Идти дольше.',56,120,45,ink,'G',w=1100)
body('Пример для старого лабиринта. Расстояния и границы не заданы окончательно.',60,166,1085,19,ink,'S',28,2)
rng=random.Random(983)
rows=[
    ('I  /  II','Дорога к горну','Устойчивые залы, мелкая добыча и первая настоящая доля. Постоянная кузня на втором.'),
    ('III  /  IV','Свой промысел','Старая жила может прокормить всю карьеру. Успеть к ней всё труднее из-за соседей.'),
    ('V  /  VI','Цена привычки','Зал остался, подход сдвинулся. Нужны запасной путь и защита. Шестой ярус переходный.'),
    ('VII  /  VIII','Долгая экспедиция','Условный месяц с дорогой. Понадобятся носильщики, обереги и время на восстановление.'),
    ('Ниже','Редкий заказ','Будешь ли рисковать ради одного клинка? Большинство отрядов так и не уйдут за десятый.')]
route=[]
for i,(label_text,title,detail) in enumerate(rows):
    y=207+i*97
    span=[485,423,346,256,166][i]
    cx=328+[0,-7,16,6,13][i]
    curve=[]
    for j in range(43):
        theta=2*math.pi*j/43
        rough=rng.uniform(.9,1.08)
        curve.append((cx+span*.49*math.cos(theta)*rough,y+56+28*math.sin(theta)*rough))
    front=curve[:22]
    d=[(u+2,v+12) for u,v in front]
    poly(front+d[::-1],['#94754e','#796144','#63523d','#524634','#352e29'][i])
    for (x1,y1),(x2,y2) in zip(front,d):
        stroke(x1,y1,x2-5,y2,ink,.5)
    poly(curve,['#9eac80','#99976f','#8a8867','#687869','#425b51'][i])
    poly(curve+[curve[0]],'#473b29',False,.9)
    for k in range(95):
        an=rng.random()*math.tau
        u=rng.random()**.5
        xx=cx+span*.427*math.cos(an)*u
        yy=y+56+math.sin(an)*u*24
        stroke(xx,yy,xx+rng.uniform(1,5),yy-.75,paper if k%3 else olive,.5)
    label(label_text,59,y+8,15.2,clay,'D')
    coords=[(cx+span*k,y+56+math.sin(k*21)*9) for k in [-.27,-.18,.08,.19,.28]]
    if i%2:coords.reverse()
    route+=coords
    label(title,625,y+20,24,ink,'G',w=519)
    body(detail,625,y+50,520,17.4,ink,'S',22.4,2)
    if i<4:stroke(625,y+83,1138,y+83,line_pale,.65)
poly(route,paper,False,4.2)
poly(route,clay,False,2.1)
for x,y in route[::5]:
    point(x,y,6,ink)
    point(x,y,3.8,cream)
finish(clay)

# 20
begin('dara','Когда придёт помощь',dark)
strip('Дара ждёт у развилки','Восьмой ярус    /    Время известия')
body('Срок встречи прошёл шесть часов назад. Гонец видел завал пять часов назад.\nСейчас он добрался до поста. Сколько времени осталось на самом деле?',60,174,1084,23.5,cream,'G',34,3)
rule(85,309,1117,brass)
for k,(hour,cap) in enumerate([('24 ч','Ждали у поста'),('25 ч','Увидели завал'),('30 ч','Дошёл гонец'),('36 ч','Срок выноса'),('43 ч','Уход без помощи')]):
    x=[90,309,537,773,1107][k]
    anchor=0 if not k else 1 if k==4 else .5
    point(x,309,9,dark);diamond(x,309,6,sage if k==2 else brass)
    label(hour,x,284,24,sage if k==2 else cream,'G',anchor)
    label(cap,x,351,18,mist,'S',anchor)
caps('Если отправиться в 30 ч',61,431,14,sage)
for i,(title,txt) in enumerate([
    ('Сразу в обход','К посту вышли за 15 минут до срока. Помощь засчитана один раз.'),
    ('Сначала разведка','К посту опоздали на 45 минут. Раненого всё равно вынесли.'),
    ('Не хватает рук','У развилки встретились. Один помощник с грузом не смог поднять носилки.')]):
    x=61+368*i
    label(title,x,491,26,cream,'G',w=345)
    body(txt,x,536,330,20,mist,'S',29,4)
stroke(61,657,1139,657,line_dark,.75)
label('Проверка пяти модулей. Сроки условны. Весть, встреча и возвращение фиксируются отдельно.',61,690,17,sage,'D',w=1090)
finish()

# 21
begin('scope','Что строить первым',paper)
caps('План    /    Первая совместная проба',60,51,13,clay)
label('Два похода и вечер между ними',56,119,46,ink,'G',w=1090)
body('На одной знакомой дороге должно произойти достаточно, чтобы появилась причина вернуться.',60,165,1080,19,ink,'S')
for i,(no,head,story,criterion) in enumerate([
    ('I','Спуск','Два подхода, три искателя, одна жила. Знакомое гнездо и стая, которая ищет корм.','Человек ставит дозор, видит угрозу и меняет приказ на месте.'),
    ('II','Постой','У весов принимают только доставленное. После дележа остаётся время на одно важное дело.','Игрок может объяснить свою долю и сказать, кто готов идти завтра.'),
    ('III','Возврат','Пока люди отдыхали, здесь была чужая артель. Одна дорога изменилась. У зарубки остался тюк.','Запись стареет, груз не удваивается, решение меняет второй выход.')]):
    y=254+122*i
    label(no,62,y,20,clay,'G',w=63)
    label(head,132,y,26,ink,'G',w=185)
    body(story,335,y-3,387,18.3,ink,'S',25,4)
    body(criterion,774,y-3,359,18.3,olive,'D',25,4)
    stroke(60,y+80,1140,y+80,line_pale,.75)
body('Открыты для обсуждения цель героя, возраст лабиринта, цена гибели и свобода ветеранов. Полный сезон стоит собирать после проверки этих двух выходов.',61,632,1076,21,clay,'I',30,2)
finish(clay)

# 22
begin('end','Попробовать самому',dark)
photo('art/quay',0,0,X,Y,fx=.48)
vignette(0,765,.97)
rect(0,0,X,750,dark,.15)
seal(90,85,31,brass)
caps('Интерфейс 01    /    Godot 4.8',145,90,14,brass)
label('Свет для зала',57,203,53,cream,'G')
body('Нажми на блеск у стены. Оставь Радана в дозоре. На тревоге можно изменить приказ, пока время стоит.',60,269,428,23,cream,'G',34,5)
for j,(key,what) in enumerate([('M','Карта капитана'),('I','Инвентарь отряда и личные вещи'),('C','Выбранный искатель'),('Пробел','Выполнить боевой приказ'),('R','Начать заново')]):
    y=437+j*38
    label(key,62,y,19,brass,'D',w=92)
    label(what,166,y,19,cream,'S',w=380)
body('Постановка решений в одном месте. Переходы по времени и фигуры условны. Полноценное движение и бой проверялись в отдельной лаборатории.',61,649,508,16.3,mist,'S',22.5,3)
caps('К содержанию',1088,711,11,cream,1)
link('index',920,685,200,50)
finish(footer=False)

pdf.save()
print('BOOK',len(order),'pages',len(assets),'images',a.out.stat().st_size,'bytes')
for failure in overflow: print('TYPE',failure)
if overflow:raise SystemExit(2)
