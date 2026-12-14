"""Обзор схемы. Надписи существуют только во время рендера плана."""
import sys,os
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import *
assert path.name in ('Bedzin mill v03.blend','Bedzin mill v04.blend')
rich=path.stem.endswith('v04')
setup()
s.cycles.max_bounces=4
s.view_settings.exposure=.33
for group in s.collection.children:
    if not group.name.startswith(('M01','M03')):group.hide_render=True
for name in ('valley_land','valley_roads','valley_brook'):s.collection.objects.link(s.objects[name])
render('farm','',1650,1100,14)
render('brook','',1650,1100,14)

if rich:
    for cam in ('hall','stores','front'):
        render(cam,'',1650,1050,18)

def ink(name,c):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    n=m.node_tree.nodes.new('ShaderNodeEmission')
    n.inputs[0].default_value=(*c,1)
    m.node_tree.links.new(n.outputs[0],m.node_tree.nodes.get('Material Output').inputs[0])
    return m
dark=ink('Чернила',(.012,.026,.03))
cream=ink('Крем',(1.5,1.34,.97))
gold=ink('Охра',(1.6,.68,.113))
font=bpy.data.fonts.load(str(Path(os.environ['WINDIR'])/'Fonts/segoeuib.ttf'))
def overlay(data,x,y,z,m):
    ob=bpy.data.objects.new('План',data)
    s.collection.objects.link(ob)
    ob.location=world(x,y,z)
    ob.rotation_euler.z=a
    ob.data.materials.append(m)
    ob.visible_shadow=False
    ob.visible_diffuse=False
    ob.visible_glossy=False
    return ob
def rect(x,y,w,h,m):
    me=bpy.data.meshes.new('Прямоугольник')
    me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)])
    overlay(me,x,y,27 if m==dark else 27.01,m)
def label(x,y,msg,w,main=False):
    rect(x,y,w,1.58,dark)
    if main:rect(x-w/2+.065,y,.13,1.58,gold)
    data=bpy.data.curves.new('Надпись','FONT')
    data.body=msg;data.font=font;data.size=1.255 if main else 1.07
    data.align_x='CENTER';data.align_y='CENTER'
    overlay(data,x,y+.035,27.04,cream if main else gold)
for x,y,t,w in [(-16.15,33.85 if rich else 32.14,'Дом мельника',10.7),(-5.08,33.6,'Сарай',5.51),(6.22,31.28,'Амбар зерна',9.7),(17.25,22.26,'Амбар муки',9.33),(-4.39,25.05,'Навес',5.53),(1.2,5.86,'Мельница',8.08)]:
    label(x,y,t,w,True)
for x,y,t,w in [(-31.88,15.78,'Въезд с дороги',9.65),(-19.1,12.41,'Ворота',5.45),(5.9,15.92,'Разворот',6.9),(10.84,10.6,'Разгрузка',6.94),(-25.8 if rich else -24.68,25.94,'Огород',5.48)]:
    label(x,y,t,w)
label(-30,-4.1,'По течению   →',10.44)
rect(17,-4,12.1,1.9,dark)
rect(16,-4,8,.066,cream)
for x in (12,16,20):rect(x,-4,.08,.51,cream)
label(21.57,-4,'8 м',2.92)
render('layout','',1800,1200,12)

# Отдельный контрольный план из прочитанного JSON, без изменения сцены на диске.
import json
manifest=json.loads((out/'bedzin_mill.json').read_text(encoding='utf8'))
assert manifest['schema']=='seneschal.farm/1'
for ob in s.collection.objects:
    if ob.name.startswith('План') and ob.location.z>O.z+26:ob.hide_render=True
mint=ink('Пешком',(.08,1.52,.83))
orange=ink('Телеги',(2.95,.58,.055))
blue=ink('Вода',(.04,.89,2.4))
pink=ink('Резерв',(1.98,.17,.48))
lemon=ink('Склад',(2.25,1.87,.11))
def stroke(points,thickness,color,layer,closed=False):
    data=bpy.data.curves.new('Разметка','CURVE')
    data.dimensions='3D'
    data.bevel_depth=thickness/2
    data.bevel_resolution=1
    sp=data.splines.new('POLY')
    sp.points.add(len(points)-1)
    for v,p in zip(sp.points,points):v.co=(p[0],p[1],0,1)
    sp.use_cyclic_u=closed
    overlay(data,0,0,layer,color)
for item in manifest['paths']+manifest['zones']:
    style={'cart':(.205,orange,24.8),'walk':(.124,mint,25.15),
           'shoreline':(.104,blue,24.8),'millrace_edge':(.13,blue,24.9),
           'no_vegetation':(.068,pink,24),'storage':(.115,lemon,24.34),
           'unloading':(.115,lemon,24.34),'farm_boundary':(.094,cream,24.2)}.get(item['role'])
    if not style:continue
    width,col,z=style
    if width>.08:stroke(item['points_m'],width+.08,dark,z-.16,item['closed'])
    stroke(item['points_m'],width,col,z,item['closed'])
def dot(x,y,r,z,c):
    data=bpy.data.meshes.new('Привязка')
    data.from_pydata([(r*math.cos(i*math.tau/32),r*math.sin(i*math.tau/32),0) for i in range(32)],[],[tuple(range(32))])
    overlay(data,x,y,z,c)
for item in manifest['points']:
    x,y,_=item['origin_m']
    role=item['role']
    if role not in ('door','road_socket','gate','prop','landing','junction'):continue
    r=.26 if role=='prop' else .32
    color={'prop':lemon,'road_socket':orange,'gate':orange,'junction':orange}.get(role,mint)
    dot(x,y,r+.081,25.55,dark)
    dot(x,y,r,25.6,color)
    if role=='door':
        u,v,_=item['x_axis']
        stroke([(x,y),(x+u*.88,y+v*.88)],.16,mint,25.8)
# Подложка из тёмного стекла над макетом для контраста штрихов.
mask=ink('Тонировка',(.007,.019,.027))
nodes=mask.node_tree.nodes
mix=nodes.new('ShaderNodeMixShader')
mix.inputs[0].default_value=.39
links=mask.node_tree.links
links.new(next(n for n in nodes if n.type=='EMISSION').outputs[0],mix.inputs[1])
links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[2])
links.new(mix.outputs[0],nodes.get('Material Output').inputs[0])
shade=bpy.data.meshes.new('Подложка')
shade.from_pydata([(-45,-15,0),(35,-15,0),(35,40,0),(-45,40,0)],[],[(0,1,2,3)])
overlay(shade,0,0,21,mask)
if rich:
    s.objects['M01.layout'].data.ortho_scale=71
rect(-6.9,37.85 if rich else 35.65,72,2.4,dark)
for x,msg,c in [(-37.9,'Телеги',orange),(-30.8,'Пешком',mint),(-23.3,'Вода',blue),(-17.7,'Граница',cream),(-9.85,'Хранение и разгрузка',lemon),(5.4,'Без растительности',pink)]:
    y=37.85 if rich else 35.65
    stroke([(x,y),(x+1.24,y)],.2,c,27.28)
    txt=bpy.data.curves.new('Легенда','FONT')
    txt.body=msg;txt.font=font;txt.size=1.145;txt.align_y='CENTER'
    overlay(txt,x+1.64,y,27.22,cream)
label(-30,-4.1,'Жёлтые точки   ·   реквизит',16.6)
render('layout','pcg-',1800,1200,12)
