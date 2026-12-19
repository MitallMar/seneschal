extends Node2D
# A pair of still artboards. This node only draws; there are no input handlers.
const W=1920.
const H=1080.
var folio:=false
var place:=Vector2.ZERO
var brass:=Color("c2a371")
var bone:=Color("eee3cb")
var dim:=Color("b8ad96")
var graphite:=Color("101415")
var deep:=Color("0c0f10")
var rust:=Color("625237")
var worn:=Color("8b7453")
var glass:=Color("a9cdb9")
var colors:=[Color("d9b677"),Color("82ada0"),Color("b1a2c6")]
var text_font:=SystemFont.new()
var roman:=SystemFont.new()
var medium:=SystemFont.new()
var ox:=SystemFont.new()
var portraits:Texture2D=preload("res://ui/faces.png")
var kit:Texture2D=preload("res://ui/kit.png")
var bag:Texture2D=preload("res://ui/pack.png")
var journal:Texture2D=preload("res://ui/book.png")

func _ready():
    texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
    roman.font_names=PackedStringArray(["Georgia","Palatino Linotype","DejaVu Serif"])
    text_font.font_names=PackedStringArray(["Segoe UI","Arial","DejaVu Sans"])
    medium.font_names=text_font.font_names
    medium.font_weight=600
    ox.font_names=roman.font_names
    ox.font_italic=true
    scale=Vector2.ONE*get_viewport().get_visible_rect().size.x/W

func ink(font:Font,s:String,x:float,y:float,pt:int,c:Color,anchor:=0.,shadow:=false,space:=0.):
    var advance:=font.get_string_size(s,HORIZONTAL_ALIGNMENT_LEFT,-1,pt).x
    if space!=0.:
        advance=space*(s.length()-1)
        for letter in s:advance+=font.get_string_size(letter,HORIZONTAL_ALIGNMENT_LEFT,-1,pt).x
    var pos:=Vector2(roundf(x-anchor*advance),y)
    if space==0:
        if shadow:draw_string(font,pos+Vector2(1,2),s,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,Color(0,0,0,.91))
        draw_string(font,pos,s,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,c)
    else:
        for ch in s:
            if shadow:draw_string(font,pos+Vector2(1,2),ch,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,Color(0,0,0,.91))
            draw_string(font,pos,ch,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,c)
            pos.x+=font.get_string_size(ch,HORIZONTAL_ALIGNMENT_LEFT,-1,pt).x+space

func line(x1:float,y1:float,x2:float,y2:float,c:Color,weight:=1.):
    draw_line(Vector2(x1,y1),Vector2(x2,y2),c,weight,true)

func diamond(x:float,y:float,r:float,c:Color,tall:=1.):
    draw_colored_polygon(PackedVector2Array([Vector2(x-r,y),Vector2(x,y-r*tall),Vector2(x+r,y),Vector2(x,y+r*tall)]),c)

func shape(x:float,y:float,w:float,h:float,cut:float)->PackedVector2Array:
    return PackedVector2Array([Vector2(x+cut,y),Vector2(x+w-cut,y),Vector2(x+w,y+cut),Vector2(x+w,y+h-cut),Vector2(x+w-cut,y+h),Vector2(x+cut,y+h),Vector2(x,y+h-cut),Vector2(x,y+cut)])

func border(edges:PackedVector2Array,c:Color,width:=1.):
    var p:=edges.duplicate()
    p.append(edges[0])
    draw_polyline(p,c,width,true)

func fading_rect(r:Rect2,c1:Color,c2:Color,vertical:=true):
    var a:=r.position
    var b:=r.end
    var points:=PackedVector2Array([a,Vector2(b.x,a.y),b,Vector2(a.x,b.y)])
    var shade:=[c1,c1,c2,c2] if vertical else [c1,c2,c2,c1]
    draw_polygon(points,PackedColorArray(shade))

func crossbar(x:float,y:float,width:float):
    var mid:=x+.5*width
    line(x,y,mid-10.,y,rust,1.3)
    line(mid+10.,y,x+width,y,rust,1.3)
    diamond(mid,y,5,brass,1.23)
    diamond(mid-10.,y,2.1,brass)
    diamond(mid+10.,y,2.1,brass)

func sigil(x:float,y:float,r:float,ring:=true):
    if ring:
        draw_circle(Vector2(x,y),r+3,Color("131713e8"))
        draw_arc(Vector2(x,y),r,0,TAU,55,brass,1.6,true)
        draw_arc(Vector2(x,y),r-4,.16,PI-.16,36,worn,1.,true)
        draw_arc(Vector2(x,y),r-4,PI+.16,TAU-.16,36,worn,1.,true)
        for i in 4:
            diamond(x+r*cos(PI*i*.5),y+r*sin(PI*i*.5),3.6,brass)
    for i in [-1,1]:
        var at:=Vector2(x+r*.192*i,y+r*.168*i)
        var brush:=PackedVector2Array()
        for p in [Vector2(-.49,.45),Vector2(-.29,.194),Vector2(.16,-.325),Vector2(.478,-.55),Vector2(.41,-.36),Vector2(.26,-.204),Vector2(-.21,.321),Vector2(-.54,.53)]:
            brush.append(at+p*r)
        draw_colored_polygon(brush,bone)

func portrait(id:int,x:float,y:float,w:float,h:float):
    var color:Color=colors[id]
    var box:=shape(x,y,w,h,7.)
    draw_colored_polygon(shape(x-5,y-5,w+10,h+10,9.),Color("0b0e0eee"))
    border(shape(x-5,y-5,w+10,h+10,9.),worn,1.)
    draw_colored_polygon(box,deep)
    var uv:=PackedVector2Array()
    for v in box:
        var q:=(v-Vector2(x,y))/Vector2(w,h)
        uv.append(Vector2((id+q.x*.993+.0035)/3.,.056+q.y*.782))
    draw_polygon(box,PackedColorArray([Color.WHITE]),uv,portraits)
    fading_rect(Rect2(x+1,y+h*.68,w-2,h*.315),Color(0,0,0,0),Color("0c1010ed"))
    border(box,color,2.)
    line(x+10,y+h+1,x+w-10,y+h+1,color,2.)
    diamond(x+w*.5,y+h+1,8.,Color("161410"))
    diamond(x+w*.5,y+h+1,5.2,color)

func token(num:int,x:float,y:float,w:float):
    draw_texture_rect_region(kit,Rect2(x,y,w,w),Rect2((num%4)*313.5+3,floori(num/4.)*313.5+3,307.5,307.5))

func item(num:int,count:int,x:float,y:float,size:float,active:=false):
    var edges:=shape(x,y,size,size,4)
    draw_colored_polygon(edges,Color("0c1012"))
    token(num,x+6,y+6,size-12)
    if count>1:
        fading_rect(Rect2(x+size-46,y+size-34,44,32),Color(0,0,0,0),Color("090d0dff"))
        ink(medium,str(count),x+size-10,y+size-9,20,bone,1,true)
    border(edges,brass if active else Color("534b3a"),2. if active else 1.)
    if active:
        border(shape(x-4,y-4,size+8,size+8,7.),rust,1.)
        diamond(x+size/2,y,6,brass)
        diamond(x+size/2,y,3,graphite)

func compass(x:float,y:float):
    var p:=Vector2(x,y)
    draw_circle(p,41,Color("10141180"))
    draw_arc(p,40,0.,TAU,64,worn,1.3,true)
    draw_arc(p,29,0.,TAU,64,Color("aa906576"),1.,true)
    for i in 32:
        var n:=Vector2.from_angle(PI*i/16.)
        draw_line(p+n*40,p+n*(33 if i%4==0 else 37),brass,1.2,true)
    for j in 4:
        var d:=Vector2.from_angle(PI*(j-1)/2.+.32)
        var side:=d.rotated(PI*.5)
        var end:=p+d*(36 if j==0 else 29)
        draw_colored_polygon(PackedVector2Array([p,end,p+side*6.]),bone if j==0 else brass)
        draw_colored_polygon(PackedVector2Array([p,end,p-side*6.]),rust)
    draw_circle(p,5,graphite)
    draw_circle(p,2,brass)
    ink(roman,"С",x+17,y-47,19,bone,.5,true)

func corner(x:float,y:float,sx:float,sy:float):
    line(x,y,x+sx*58.,y,brass,2.)
    line(x,y,x,y+sy*58.,brass,2.)
    line(x,y+sy*19,x+sx*19,y,brass,1.5)
    line(x,y+sy*29,x+sx*29,y,worn,1.)
    diamond(x+sx*12,y+sy*12,4.,brass)
    diamond(x+sx*58,y,2.8,brass)
    diamond(x,y+sy*58,2.8,brass)

func road():
    fading_rect(Rect2(0,0,W,196),Color("040608b9"),Color("03050700"))
    fading_rect(Rect2(0,H-209,W,209),Color("03050700"),Color("030608bb"))
    sigil(83,79,31)
    ink(medium,"ПЕРВЫЙ ЯРУС",137,64,16,brass,0,true,3.8)
    ink(roman,"Берег у Расщелины",136,107,34,bone,0,true)
    compass(1824,96)
    var people:=["Страж","Разведчица","Маг"]
    for i in 3:
        var x:=61.+i*134.
        portrait(i,x,862,113,134)
        ink(text_font,people[i],x+56.5,1035,19,bone,.5,true)
    var names:=["Поклажа","Карта","Записи"]
    for j in 3:
        var x:=1542.+j*130.
        var y:=964.
        var frame:=shape(x-43,y-43,86,86,15)
        draw_colored_polygon(frame,Color("0d1113ed"))
        border(frame,worn,1.5)
        if j==0:draw_texture_rect(bag,Rect2(x-37,y-37,74,74),false)
        if j==1:token(15,x-34,y-34,68)
        if j==2:draw_texture_rect(journal,Rect2(x-34,y-34,68,68),false)
        ink(text_font,names[j],x,1037,20,bone,.5,true)
    var px:=roundf(place.x)
    var py:=roundf(place.y)
    var y:=py-54.
    var ground:=shape(px-61.,y-28.,122.,39.,9.)
    draw_colored_polygon(ground,Color("101918eb"))
    border(ground,Color("819680ad"))
    ink(roman,"Друза",px,y,23,Color("d0edda"),.5,true)
    line(px,y+11,px,py-17,glass,1.13)
    diamond(px,py-14,4.2,glass,1.3)

func _draw():
    if folio:inventory()
    else:road()

func tally(x:float,y:float,s:String,v:String):
    ink(text_font,s,x,y,23,dim)
    ink(medium,v,x+361,y,23,bone,1.)
    line(x,y+17,x+361,y+17,Color("4e4639"))

func inventory():
    draw_rect(Rect2(0,0,W,H),Color("07090bd1"))
    var panel:=shape(125,94,1670,892,20)
    draw_colored_polygon(panel,Color("101415"))
    border(panel,brass,2.)
    border(shape(134,103,1652,874,16.),rust,1.)
    for i in [1,-1]:
        for j in [1,-1]:corner(960-807*i,540-418*j,i,j)
    # Frontispiece and headings
    sigil(229,192,37)
    ink(medium,"БЕРЕГ У РАСЩЕЛИНЫ",301,172,17,brass,0,false,3.)
    ink(roman,"Поклажа отряда",298,233,54,bone)
    var x:=1696.
    line(x-11,181,x+11,203,brass,2.)
    line(x-11,203,x+11,181,brass,2.)
    draw_arc(Vector2(x,192),27,0.,TAU,32,rust,1.3,true)
    crossbar(190,282,1540)
    # Left leaf
    draw_colored_polygon(shape(188,325,461,558,8),Color("0c0f10"))
    draw_texture_rect(bag,Rect2(187,342,461,461),false)
    ink(ox,"Походный ранец",417,832,27,bone,.5)
    line(244,854,384,854,rust,1.)
    sigil(418,854,14,false)
    line(450,854,590,854,rust,1.)
    line(684,328,684,884,rust)
    # Centre leaf
    ink(roman,"Находки",739,361,34,bone)
    for i in 4:item(i,[4,3,2,1][i],739+134*i,390,116,i==0)
    ink(roman,"Снаряжение и припасы",739,587,33,bone)
    for i in 8:item(4+i,[2,1,1,4,5,9,3,3][i],739+134*(i%4),615+134*floori(i/4.),116)
    line(1307,328,1307,884,rust)
    # Facing page, mineral study
    ink(medium,"ОТБОРНЫЕ",1521,354,18,glass,.5,false,3.8)
    ink(roman,"Кристаллы",1520,409,43,bone,.5)
    token(0,1378,431,286)
    tally(1346,744,"Количество","4 шт.")
    tally(1346,801,"Заряд","56 %")
    tally(1346,858,"Масса","2,24 кг")
    crossbar(190,921,1540)
