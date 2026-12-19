"""Lay out the original artwork and the separate Godot renders for review.
Run using Python with reportlab and Pillow. No image retouching or inpainting.
"""
from pathlib import Path
import sys
from reportlab import rl_config
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from PIL import Image

root=Path(sys.argv[1])
dest=Path(sys.argv[2])
art=root/'Рисунки'
shots=root/'Кадры Godot'
rl_config.useA85=False
for f,n in [('Georgia','georgia'),('Italic','georgiai'),('Body','segoeui'),('Semi','seguisb')]:
    pdfmetrics.registerFont(TTFont(f,'C:/Windows/Fonts/'+n+'.ttf'))
C=canvas.Canvas(str(dest),pagesize=(960,600),pageCompression=1)
C.setTitle('Две зарубки · Доля искателя')
C.setAuthor('Устье')
C.setSubject('Первый визуальный концепт. Кадры Godot 4.8, эскизы интерфейса и иллюстрации.')
W,H=1920,1200
black='#101415'
gold='#C6A470'
old='#8B795D'
chalk='#F5E9CE'
dim='#CEC6B8'
muted='#A19D91'
hair='#635439'
lead='#1C2324'
def rect(x,y,w,h,tone):
    C.setFillColor(HexColor(tone));C.rect(x,H-y-h,w,h,stroke=0,fill=1)
def line(a,b,tone=hair,width=1):
    C.setStrokeColor(HexColor(tone));C.setLineWidth(width)
    C.line(a[0],H-a[1],b[0],H-b[1])
def poly(points,tone):
    q=C.beginPath()
    for i,(x,y) in enumerate(points):
        (q.moveTo if i==0 else q.lineTo)(x,H-y)
    q.close()
    C.setFillColor(HexColor(tone));C.drawPath(q,stroke=0,fill=1)
def diamond(x,y,r=5,color=gold):
    poly([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],color)
def mark(x,y,r=34):
    for i in [-1,1]:
        poly([(x+r*(a+.19*i),y+r*(b+.17*i)) for a,b in
              [(-.54,.56),(-.21,.117),(.16,-.325),(.478,-.55),(.41,-.36),(.26,-.204),(-.21,.321)]],chalk)
def text(s,x,y,pt,f='Body',color=chalk,align=0,kern=0,maxw=1880):
    width=pdfmetrics.stringWidth(s,f,pt)+max(0,len(s)-1)*kern
    assert width<=maxw and x-align*width>=0 and x+(1-align)*width<=W,(s,width,maxw)
    q=C.beginText(x-width*align,H-y)
    q.setFillColor(HexColor(color));q.setFont(f,pt);q.setCharSpace(kern)
    q.textOut(s)
    C.drawText(q)
def image(p,x=0,y=0,w=W,h=1080):
    with Image.open(p) as im: srcw,srch=im.size
    assert abs(srcw/srch-w/h)<.013,(str(p),srcw/srch,w/h)
    C.drawImage(str(p),x,H-y-h,w,h)
def leaf(n,name):
    C.saveState();C.scale(.5,.5)
    rect(0,0,W,H,black)
    C.bookmarkPage('sheet-%d'%n)
    C.addOutlineEntry(name,'sheet-%d'%n,level=0)
def finish():
    C.restoreState();C.showPage()
def foot(n,title,desc,kind):
    rect(0,1080,W,120,black)
    line((0,1081),(W,1081),hair,2)
    text('%02d'%n,56,1152,28,'Italic',gold)
    line((116,1108),(116,1172),hair)
    text(title,149,1152,34,'Georgia',chalk,maxw=495)
    text(desc,645,1149,24,'Body',dim,maxw=880)
    text(kind,1858,1148,18,'Semi',gold,1,2.1,365)
    finish()
def page(n,p,title,desc,kind):
    leaf(n,title);image(p)
    foot(n,title,desc,kind)
def stamp(x,y,label):
    d=pdfmetrics.stringWidth(label,'Semi',18)+len(label)*2.1
    rect(x,y,d+46,46,black)
    text(label,x+23,y+30,18,'Semi',gold,0,2.1)
def tint_strip(x,y,w,cells):
    step=w/len(cells)
    for i,(name,col) in enumerate(cells):
        a=x+step*i
        rect(a,y,step-6,32,col)
        text(name,a,y+73,24,'Georgia',chalk,maxw=step-12)
        text(col,a,y+105,17,'Semi',muted,0,1.8)
# Cover. The field is a game-engine frame, used uncropped.
leaf(1,'Две зарубки')
image(shots/'06-ustup.png')
C.saveState()
C.setFillAlpha(.50);rect(0,0,1920,3,black)
C.restoreState()
text('УСТЬЕ',83,93,26,'Semi',gold,kern=7.6)
line((242,83),(459,83),gold,1.45);diamond(464,83,4.6)
text('Доля искателя',75,206,100,'Georgia',chalk)
text('Две зарубки',81,274,42,'Italic',dim)
line((55,1086),(1865,1086),hair,1.5)
mark(95,1141,41)
text('ПЕРВЫЙ КОНЦЕПТ',164,1151,22,'Semi',gold,kern=3.1)
text('Берег у Расщелины',960,1151,30,'Georgia',chalk,.5)
text('КАДР GODOT 4.8',1855,1151,19,'Semi',gold,1,2.6)
finish()
page(2,shots/'13-pohod-16m.png','На тропе','Цвет рамки портрета повторяется у ног искателя.','GODOT   /   16 М   ·   49°')
page(3,shots/'14-poklazha.png','Поклажа отряда','На крупном рисунке видны швы и потёртости кожи.','GODOT   /   ЭСКИЗ ОКНА')
leaf(4,'От рисунка к сцене')
for j,(left,right) in enumerate([('quay.png','05-blizko.png'),('wide.png','07-obshchiy.png')]):
    image(art/left,0,540*j,960,540)
    image(shots/right,960,540*j,960,540)
    stamp(25,j*540+21,'РИСУНОК')
    stamp(985,j*540+21,'GODOT   /   '+('8,65 М' if j==0 else '32 М'))
line((960,0),(960,1080),black,5)
line((0,540),(1920,540),black,5)
foot(4,'От рисунка к сцене','Общий мотив — свет фонаря между водой и раздвоенной скалой.','СРАВНЕНИЕ РАКУРСОВ')
page(5,art/'party.png','Походная одежда','Красная шерсть, оливковый капюшон и дорожный плащ цвета индиго.','ЭСКИЗ КОСТЮМОВ')
page(6,shots/'10-siluety.png','Вид со спины','Стража выдаёт скатка, разведчицу — моток верёвки, мага — тубус.','GODOT   /   МИНИАТЮРЫ')
page(7,shots/'16-ottenki.png','Силуэты за стеной','Красный край показан на той же фигуре стража.','GODOT   /   ЦВЕТОВАЯ ПРОБА')
page(8,art/'faces.png','Лица отряда','Латка на шлеме, штопка на капюшоне и стежки на воротнике.','РИСУНОК   /   ПОРТРЕТЫ')
leaf(9,'Знак отряда')
rect(0,0,W,1080,'#0C0F10')
text('ЗНАК ОТРЯДА',91,83,19,'Semi',gold,kern=3.7)
text('Две зарубки',86,162,63,'Georgia',chalk)
line((552,146),(1830,146),hair)
diamond(550,146)
image(art/'pack.png',161,191,693,693)
image(art/'book.png',1093,216,644,644)
mark(960,533,63)
line((960,241),(960,432),hair)
line((960,636),(960,830),hair)
text('Бирка на ранце',508,894,31,'Italic',dim,.5)
text('Обложка записной книги',1415,894,31,'Italic',dim,.5)
palette=[('Графит','#34393C'),('Озёрная вода','#28514E'),('Конопля','#C3A979'),('Марена','#853E30'),('Олива','#6B7048'),('Индиго','#464B69'),('Латунь','#B18D57')]
tint_strip(90,934,1746,palette)
foot(9,'Мел и кожа','Один рисунок повторяется на скале, бирке и обложке.','ПРЕДМЕТЫ   /   ПАЛИТРА')
page(10,shots/'15-pohod-32m.png','Дальний план','С высоты легче всего различить фонарь и светлую скатку.','GODOT   /   32 М   ·   54°')
C.save()
