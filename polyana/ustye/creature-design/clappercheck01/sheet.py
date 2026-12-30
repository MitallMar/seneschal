"""Diagnostic montage of the same creature at a single fixed projection."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'spitterlook01'))
from boards import *
d=Path(sys.argv[1])
page=Image.new('RGB',(1520,1150),BG)
title(page,'Хлопун    /    Пять створок','DI-0017 · v01      /      Godot 4.8     ·     49°')
label(page,(44,136),'Как сейчас',24,DIM)
label(page,(522,136),'После разворота граней',24,ACC)
label(page,(1006,136),'Закрытый бутон',24,ACC)
for i,(k,t) in enumerate([('import',0),('after',0),('after',45)]):
    src=d/('%s-%02d.png'%(k,t))
    tile=panel(470,449).copy()
    img=Image.open(src).crop((45,0,643,616))
    img.thumbnail((462,443),Image.Resampling.LANCZOS)
    place(tile,img,(235,224))
    page.paste(tile,(42+i*483,171))
label(page,(42,657),'Изменены только направление граней и нормали пяти створок. Окраска, свет и движение прежние.',21,DIM,'segoeui')
line(page,(42,702),(1478,702))
label(page,(42,750),'Как меняется силуэт',30,LIGHT,'georgia')
label(page,(1478,753),'После разворота граней     /     Время от начала приёма',19,DIM,'segoeui','rm')
for i,(t,name) in enumerate([(0,'Открыт'),(27,'Перед ударом'),(30,'Хлопок'),(45,'Закрыт'),(75,'Возврат')]):
    x=42+i*289
    area(page,x,793,280,235,d/('after-%02d.png'%t),True)
    label(page,(x,1062),name,21,LIGHT)
    label(page,(x,1096),('%.1f с'%(t/30.)).replace('.',','),18,ACC)
page.save(d.parent/'Compare.png')
