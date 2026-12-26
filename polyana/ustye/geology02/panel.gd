extends Control
# One 1600 × 900 logical canvas. Viewport stretch preserves the aspect ratio.
var world
var face:=SystemFont.new()
var serif:=SystemFont.new()
var glyphs:=[]
var hover:=-1
var sliding:=-1
var labels:=false
var note:=""
var note_left:=0.
const EDGE:=Color("827657")
const COL:=Color("d9b780")
const TYPE:=Color("f7efdf")
const MUTED:=Color("b1c6c3")
const BLUE:=Color("78d1ce")
const RED:=Color("e5996a")
const INK:=Color("0d191cef")
const PAPER:=Color("17272b")
const POS:=1230.
const LINE:=336.
const NAMES:=["Уровень озера","Обвал","Наклон пластов","Направление пластов","Ширина перешейка","Высота отвала"]
const NOTES:=[
    "Низкая вода открывает отмель справа от острова.",
    "Склон отступает. Осколки и пыль спускаются к озеру.",
    "Угол падения меняет наклон скал и полосы породы.",
    "Поворачивает падение пластов в плане.",
    "Ширина верха арки в её центральном сечении.",
    "Высота насыпи над сухой площадкой у штольни."
]
const VIEWS:=["Общий вид","Озеро","Обвал","Сухой отвал","Перешеек","Отмель"]
const STYLES:=["Межень","Полная чаша","После обвала"]

func _ready():
    face.font_names=["Segoe UI","Arial"]
    serif.font_names=["Georgia","Times New Roman"]
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    resized.connect(queue_redraw)

func slab(rect:Rect2):
    draw_rect(rect,INK)
    draw_rect(rect.grow(-1),Color("83775495"),false,1.35)
func text_at(x:float,y:float,s:String,px:=19,ink:=TYPE,f:Font=null):
    draw_string(f if f else face,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_LEFT,-1,px,ink)
func align_text(x:float,y:float,w:float,s:String,px:=19,ink:=TYPE,align:=HORIZONTAL_ALIGNMENT_CENTER):
    draw_string(face,Vector2(x,y),s,align,w,px,ink)
func button(box:Rect2,title:String,key:int,selected:=false,px:=18,quiet:=false):
    glyphs.append([key,box])
    var tone:=Color("51412e") if selected else (Color("324749") if key==hover else PAPER)
    if not quiet or key==hover or selected:
        draw_rect(box,tone)
        draw_rect(box,Color("998456") if selected else Color("37494a"),false,1.)
    align_text(box.position.x,box.get_center().y+px*.35,box.size.x,title,px,COL if selected else TYPE)

func announce(s:String):
    note=s
    note_left=2.2
    queue_redraw()

func _process(d:float):
    if note_left>0.:
        note_left-=d
        if note_left<=0.:queue_redraw()

func limit(i:int)->Array:
    return world.active.limits[i] if world.zone else world.SLIDERS[i]

func value_for(i:int)->float:
    return world.active.params[i] if world.zone else world.values[i]

func slider_x(i:int)->float:
    var lim=limit(i)
    return POS+LINE*inverse_lerp(lim[0],lim[1],value_for(i))

func slider(i:int):
    var y:=146.+i*65.
    var tone:Color=[BLUE,RED,COL,COL,COL,RED][i]
    var hot:bool=hover==i or i==sliding
    var value:=value_for(i)
    var number:String=[("%.2f м"%value),("%d %%"%roundi(value*100.)),("%d°"%roundi(value)),("%d°"%roundi(value)),("%.2f м"%value),("%.2f м"%value)][i]
    if world.zone:number=world.active.readout(i)
    text_at(POS,y,world.active.names[i] if world.zone else NAMES[i],20,TYPE)
    align_text(POS+227.,y,LINE-227.,number.replace(".",","),20,tone,HORIZONTAL_ALIGNMENT_RIGHT)
    var rail:=Rect2(POS,y+24.,LINE,4.)
    var x:=slider_x(i)
    draw_rect(rail,Color("415554"))
    draw_rect(Rect2(POS,rail.position.y,x-POS,4.),tone)
    for k in 5:
        draw_line(Vector2(POS+LINE*.25*k,y+34),Vector2(POS+LINE*.25*k,y+38),Color("6d7f78"),1.)
    if i==0 and world.zone==0:
        var notch:float=POS+LINE*inverse_lerp(world.SLIDERS[0][0],world.SLIDERS[0][1],world.sill)
        draw_line(Vector2(notch,y+18),Vector2(notch,y+34),BLUE,2.)
    var p:=Vector2(x,y+26.)
    draw_circle(p,12. if hot else 10.,INK)
    draw_circle(p,8.5 if hot else 7.,tone)
    glyphs.append([i,Rect2(POS-10,y+6.,LINE+20,44.)])

func compass(x:float,y:float):
    var c:=Vector2(x,y)
    draw_circle(c,27.,EDGE,false,1.3,true)
    var a:=deg_to_rad(world.active.heading if world.zone else world.yaw)
    var v:=Vector2(sin(a),-cos(a))
    var q:=v.orthogonal()
    draw_colored_polygon(PackedVector2Array([c+v*23.,c+q*6.,c-v*23.,c-q*6.]),Color("425751"))
    draw_colored_polygon(PackedVector2Array([c+v*23.,c+q*6.,c,c-q*6.]),COL)
    draw_circle(c,2.4,TYPE)
    for j in 4:
        draw_line(c+v*27.,c+v*31.,EDGE,2.,true)
        v=v.orthogonal()

func marker(k:int,at:Vector3,offset:Vector2):
    var pt:Vector2=world.cam.unproject_position(at)
    var end:=pt+offset
    var w:=face.get_string_size(VIEWS[k],HORIZONTAL_ALIGNMENT_LEFT,-1,18).x+30
    var r:=Rect2(end.x-w*.5,end.y-18,w,35)
    if not Rect2(6,106,1180,626).encloses(r):return
    draw_line(pt,end,Color("f3d9a1d9"),1.7,true)
    draw_circle(pt,5.,INK)
    draw_circle(pt,3.,COL)
    button(r,VIEWS[k],k+10,hover==k+10,18)

func _draw():
    if not world:return
    glyphs.clear()
    slab(Rect2(24,22,488,88))
    compass(72.,66.)
    text_at(119,52,["СТАРЫЕ ОЗЁРА     ·     02","СКВОЗНОЙ ХОД     ·     02","ГЛУБОКИЙ РАЗЛОМ     ·     02"][world.zone],16,COL)
    text_at(118,89,"Геологическая лаборатория",28,TYPE,serif)
    slab(Rect2(24,118,488,55))
    button(Rect2(30,124,134,43),"Камень 01",50,world.classic)
    button(Rect2(169,124,144,43),"Камень 02",51,not world.classic)
    button(Rect2(318,124,188,43),"Сглаживание",52,world.softened and not world.classic)
    slab(Rect2(1206,22,384,856))
    slab(Rect2(528,22,659,66))
    for k in 3:
        button(Rect2(534+k*216,28,212,54),["F7   Озеро","F8   Круглый ход","F9   Уступы"][k],60+k,k==world.zone,20)
    if world.zone==2 and world.active.idx==4:levels()
    if world.zone:area()
    else:basin_controls()
    footer()

func basin_controls():
    text_at(POS,60,"Состояние участка",25,TYPE,serif)
    button(Rect2(1229,76,88,36),STYLES[0],30,world.preset==0,16)
    button(Rect2(1323,76,119,36),STYLES[1],31,world.preset==1,16)
    button(Rect2(1448,76,122,36),STYLES[2],32,world.preset==2,16)
    for i in 6:slider(i)
    draw_line(Vector2(POS,533),Vector2(POS+LINE,533),Color("645a42"),1.3)
    var diff:float=world.sill-world.values[0]
    var dry:=diff>=0.
    text_at(POS,567,"Отмель открылась" if dry else "Отмель под водой",21,BLUE if dry else TYPE)
    var status:=("Запас высоты" if dry else "Глубина над гребнем")+"   "+("%.2f м"%absf(diff)).replace(".",",")
    text_at(POS,597,status,18,MUTED)
    text_at(POS,627,"Верх отвала",18,MUTED)
    align_text(POS+133,627,203,"выше воды на "+("%.2f м"%world.dry_diff()).replace(".",","),17,COL,HORIZONTAL_ALIGNMENT_RIGHT)
    var count:int=world.fallen_count()
    text_at(POS,657,"Сошедшие глыбы",18,MUTED)
    align_text(POS+219,657,LINE-219,str(count)+" из 36",18,RED,HORIZONTAL_ALIGNMENT_RIGHT)
    button(Rect2(POS,682,208,42),"Древняя кромка",42,world.show_line)
    button(Rect2(POS+216,682,120,42),"Метки",43,labels)
func levels():
    var room=world.active
    var prev:=-99.
    for i in room.spans.size():
        var pt:Vector2=room.cam.unproject_position(room.spans[i])
        if pt.y<111. or pt.y>745. or pt.y-prev<36.:continue
        if pt.x<135. or pt.x>1030.:continue
        var left:bool=i%2==0 and pt.y>192.
        var tip:=Vector2(245. if left else 945.,pt.y)
        var button_rect:=Rect2(139. if left else 945.,pt.y-17,106,34)
        var label:="%d м"%roundi(room.height+room.spans[i].y)
        draw_line(tip,pt,Color("d8bd8cb2"),1.4,true)
        draw_circle(pt,4.,COL)
        button(button_rect,label,90+i,hover==90+i,17)
        prev=pt.y

func area():
    var place=world.active
    text_at(POS,60,"Сечение хода" if world.zone==1 else "Рельеф яруса",25,TYPE,serif)
    for k in 3:
        button(Rect2(POS+114*k,76,108,36),place.cameras[k],30+k,place.preset==k,16)
    for k in 6:slider(k)
    draw_line(Vector2(POS,533),Vector2(POS+LINE,533),Color("645a42"),1.3)
    var s:Array=place.info()
    text_at(POS,567,s[0],21,BLUE)
    for k in 3:
        text_at(POS,597+30*k,s[1+k*2],18,MUTED)
        align_text(POS+173,597+30*k,163,s[2+k*2],18,COL,HORIZONTAL_ALIGNMENT_RIGHT)
    button(Rect2(POS,682,169,42),place.a_text,42,place.toggle_a)
    button(Rect2(POS+175,682,161,42),place.b_text,43,place.toggle_b)

func footer():
    var flipped:bool=world.active.comparing if world.zone else world.swapped
    button(Rect2(POS,736,163,43),"Запомнить",40)
    button(Rect2(POS+173,736,163,43),"Вернуть" if flipped else "Сравнить",41,flipped)
    button(Rect2(POS,802,161,49),"R   Сбросить",44,false,18,true)
    button(Rect2(POS+172,802,164,49),"H   Скрыть",45,false,18,true)
    slab(Rect2(24,774,1163,57))
    for k in 6:
        var titles=world.active.titles if world.zone else VIEWS
        button(Rect2(30+192*k,780,185,45),str(k+1)+"   "+titles[k],10+k,k==(world.active.idx if world.zone else world.view),18)
    slab(Rect2(24,836,1163,42))
    align_text(30,863,1152,"ЛКМ   сдвиг    ·    ПКМ   поворот    ·    Колесо   масштаб    ·    B   камень    ·    Tab   сравнение    ·    H   панель    ·    Esc   выход",17,MUTED)
    if not world.zone and labels and world.span>=17.:
        marker(1,Vector3(-3.2,world.values[0],-1.6),Vector2(-56,-54))
        marker(2,Vector3(5.,3.12,-8.32),Vector2(82,-58))
        marker(3,Vector3(15.6,4.,2.),Vector2(-53,-61))
        marker(4,Vector3(-4.,2.,4.22),Vector2(-31,68))
        marker(5,world.ford_point(8.7),Vector2(48,64))
    var help:=note if note_left>0. else ""
    if hover>=0 and hover<6:help=world.active.tips[hover] if world.zone else NOTES[hover]
    if hover in [50,51]:help="B   Сравнить материал в одном ракурсе."
    if hover==60:help="Первый этюд и обработанный камень. Клавиша B переключает вид."
    if hover==61:help="80 м округлого хода с регулируемым сечением."
    if hover==62:help="От 50 до 500 м. В разрезе можно выбрать высоту перехода."
    if hover>=90:help="Открыть арку на этой отметке."
    if hover==52:help="Сравнить плавность скал при новой окраске."
    if world.zone==2 and sliding in [0,1] and world.active.refreshing:
        help="Отпустите ползунок или сделайте паузу для перестроения разлома."
    if hover==45:help="Вернуть панель можно клавишей H или двойным щелчком."
    if hover==42 and not world.zone:help="Светлая полоса отмечает прежнюю воду на высоте 1,36 м."
    if hover==40:help="Записать параметры выбранного участка до закрытия."
    if hover==41:help="Сравнение с запомненным видом без смены камеры."
    if help!="":
        var width:=face.get_string_size(help,HORIZONTAL_ALIGNMENT_LEFT,-1,19).x+44.
        slab(Rect2(605.-width/2.,702,width,46))
        align_text(605.-width/2.,733,width,help,19,TYPE)

func hit(pt:Vector2)->int:
    if visible:
        for record in glyphs:
            if record[1].has_point(pt):return record[0]
    return -1

func scale_param(k:int,x:float):
    var lim=limit(k)
    world.set_value(k,lerpf(lim[0],lim[1],clampf((x-POS)/LINE,0.,1.)))

func handle(e)->bool:
    if not visible:return false
    var xy:Vector2=e.position
    if e is InputEventMouseMotion:
        var k:=hit(xy)
        if k!=hover:hover=k;queue_redraw()
        if sliding!=-1:
            scale_param(sliding,xy.x)
            return true
    if e is InputEventMouseButton:
        if e.button_index==MOUSE_BUTTON_LEFT and not e.pressed:
            if sliding!=-1:sliding=-1;queue_redraw();return true
            return false
        var k:=hit(xy)
        if k>=0 and e.pressed:
            if e.button_index==MOUSE_BUTTON_LEFT:
                if k<6:
                    if e.double_click:world.set_value(k,world.active.initial[k] if world.zone else world.FACTORY[k])
                    else:
                        sliding=k
                        scale_param(k,xy.x)
                else:world.command(k)
            if k<6 and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
                world.set_value(k,value_for(k)+limit(k)[2]*(1. if e.button_index==MOUSE_BUTTON_WHEEL_UP else -1.))
            return true
    return (xy.x>=1206. or xy.y>=774. or (xy.x<512. and xy.y<173.) or xy.y<89.) and not world.dragging and not world.orbit
