extends Control
# A single 1600 × 900 coordinate system for the etched frames, measured text and hit regions.
const W = 1600.0
const H = 900.0
const INK = Color("101817")
const PANEL = Color("131a19")
const BRASS = Color("ceac72")
const CREAM = Color("f5ead2")
const MUTED = Color("c5bca8")
const FAINT = Color("9b9587")
const THREAD = Color("67573e")
const DIM = Color("463e31")
const MINT = Color("abcfbd")
const ALERT = Color("ffab8b")
const DARKRED = Color("522b24")
const PERSON = [Color("e0b56d"),Color("94c5b3"),Color("c4add6")]
const TEXT = 0
const SERIF = 1
const BOLD = 2
const ITALIC = 3
var fonts = []
var faces = preload("res://ui/faces.png")
var kit = preload("res://ui/kit.png")
var pack = preload("res://ui/pack.png")
var book = preload("res://ui/book.png")
var plate = preload("res://atlas.png")
var panorama = preload("res://ustye.png")
var hot = ""
var focus_key = ""
var targets = []
var faults = []
var audit = false
var mouse = Vector2(-1,-1)
var hint = ""
var selected = 0
var trip = preload("res://trip.gd").new()
var sheet = ""
var inn = ""
var world
var pending = ""
var running = false
var focus_item = "ore"
var layer = "self"
var note_index = -1
var main_action = ""
var feedback = ""
var time_feedback = 0.
var ask_reset = false
var show_labels = false
var draw_faces = true

# All wearable objects are example drawings with gear_owner slots; team cargo is counted only in trip.counts.
const EQUIPMENT = [
    ["Железный шлем","Старая вмятина у виска. Радан подбил обод войлоком. В дозоре слышит свисток с обеих сторон."],
    ["Дорожный плащ","Выцветшая шерсть. Лада зашила порванную полу у перевоза."],
    ["Стёганка","Лёгкая защита под щит. Руки свободны для верёвки и работы кайлом."],
    ["Щит с кромкой","Кожаная обивка держит коготь, но тяжёлый удар всё равно отдаёт в плечо."],
    ["Капюшон","Швы промазаны воском. У воды Тала снимает капюшон, чтобы лучше слышать."],
    ["Тисовый лук","Пока обе руки заняты, Тале трудно поддеть кристалл. Для работы она убирает лук за спину."],
    ["Колчан","Сухая кожа не даёт оперению намокнуть у переправы."],
    ["Наручи","Правая пряжка заменена шнуром. Легко затянуть одной рукой."],
    ["Мантия Веи","Подкладка закрывает от сквозняка. От глубины защищает оберег."],
    ["Тубус","Вея бережёт записки мастера. Для карты на долгой смене у неё редко остаётся время."],
    ["Сапоги","Латка на подошве держит второй выход. У кузни её стоит сменить."],
    ["Поясная сума","Личные мелочи остаются на поясе, когда в бою сбрасывают ранец."],
    ["Короткий клинок","Клинок с караульного двора. Выручает, когда в тесноте не развернуться."],
    ["Нож в ножнах","Лезвие для ремешка и пряди. Снимать им кристалл нельзя, для этого нужен клин."],
    ["Скатка","Стёганое одеяло и сухая смена под двумя ремнями."],
    ["Медяки","Монеты из личной доли."]
]
const OUTFITS = [[3,0,1,2,12,10,11,14],[5,4,6,7,10,11,13],[8,9,10,11,14,13]]
var garment=preload("res://ui/gear.webp")
var dressed_figures=preload("res://ui/cast.webp")
var gear_owner=-1
var garment_id=3
var mini=false

func gear_tex(idx,rect):
    var dw=garment.get_width()*.25
    draws(garment,rect,Rect2((idx%4)*dw+3.,floori(idx/4.)*dw+3.,dw-6.,dw-6.))

func object_tex(id,rect,modulate_color=Color.WHITE):
    if id!="wedge":
        item_image(trip.ITEMS[id][1],rect,modulate_color)
        return
    var p=rect.get_center()
    var s=rect.size.x*.0096
    draw_set_transform(p,.58,Vector2(s,s))
    draw_rect(Rect2(-47,-47,94,94),Color("0d1114"))
    draw_colored_polygon(PackedVector2Array([Vector2(-12,-37),Vector2(12,-36),Vector2(7,39),Vector2(-4,39)]),Color("cfb58c"))
    draw_colored_polygon(PackedVector2Array([Vector2(7,-36),Vector2(12,-36),Vector2(7,39),Vector2(2,39)]),Color("765333"))
    draw_colored_polygon(PackedVector2Array([Vector2(-12,-36),Vector2(-5,-36),Vector2(-2,38),Vector2(-4,38)]),Color("ecd6aa"))
    for j in 9:
        line(-13,-31+2.6*j,13,-28+2.58*j,Color("5a3826"),3.)
        line(-12,-30.7+2.5*j,12,-27.5+2.5*j,Color("9e6336") if j%3 else Color("ba9166"),1.1)
    line(-5,5,-4,37,Color("f7ddb3"),1)
    line(3,3,2,32,Color("9c7d52"),.54)
    draw_set_transform(Vector2.ZERO)

func inventory_scope():
    var cur=-1
    for j in 4:
        var tint=BRASS if j==0 else PERSON[j-1]
        var b=Rect2(94+j*94,204,82,62)
        var t="Отряд" if j==0 else trip.PEOPLE[j-1][0]
        var over=hit("scope:"+str(j),b,"Общий груз" if j==0 else "На ком   ·   "+t)
        if j==0:
            draw_texture_rect(pack,Rect2(b.position+Vector2(18,3),Vector2(46,45)),false)
        else:
            portrait(j-1,Rect2(b.position+Vector2(17,2),Vector2(48,46)))
        if gear_owner==cur or over:panel(b.grow(1.),Color.TRANSPARENT,tint,6.,1.4)
        text(t,b.get_center().x,b.end.y-1,15,tint if gear_owner==cur or over else MUTED,BOLD,.5,78,true)
        cur+=1

func outfit():
    var data=trip.PEOPLE[gear_owner]
    var tone=PERSON[gear_owner]
    var area=Rect2(100,289,350,505)
    panel(area.grow(3),INK,tone,8)
    var dw=dressed_figures.get_width()/3.
    draws(dressed_figures,area,Rect2(dw*gear_owner+dw*.011,0,dw*.978,dressed_figures.get_height()))
    line(474,214,474,805,DIM)
    line(1046,214,1046,805,DIM)
    var x=516
    caps("На искателе",x,246,tone)
    text(data[0],x,299,37,CREAM,SERIF)
    for k in OUTFITS[gear_owner].size():
        var id=OUTFITS[gear_owner][k]
        var box=Rect2(x+(k%4)*123,340+floori(k/4.)*121,105,105)
        var hover=hit("gear:"+str(id),box)
        panel(box,Color("0c1213"),tone if hover or garment_id==id else THREAD,8,1.3)
        gear_tex(id,box.grow(-6))
        if garment_id==id:
            panel(box.grow(-3.),Color.TRANSPARENT,tone,6.)
            jewel(box.get_center().x,box.position.y,4,tone)
    rule(x,607,472)
    text("Личные вещи",x,657,26,CREAM,SERIF)
    para("Место под находки уже рассчитано с учётом того, что надето на людях.",x,698,465,20,MUTED,TEXT,28,3)
    button("scope:all","К общей поклаже",Rect2(x,757,470,49),"","green")
    var gear=EQUIPMENT[garment_id]
    caps("Надето",1287,243,tone,15,.5,380)
    text(gear[0],1287,299,31,CREAM,SERIF,.5,413)
    gear_tex(garment_id,Rect2(1164,324,245,245))
    para(gear[1],1085,617,402,21,MUTED,TEXT,30,4)
    button("view_hero","Лист искателя",Rect2(1085,756,409,49))

func setup_fonts():
    for style in [0,1,2,3]:
        var f = SystemFont.new()
        f.font_names = PackedStringArray(["Georgia","Palatino Linotype","DejaVu Serif"]) if style in [1,3] else PackedStringArray(["Segoe UI","Arial","DejaVu Sans"])
        f.font_weight = 600 if style == 2 else 400
        f.font_italic = style == 3
        f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_ONE_HALF
        fonts.append(f)

func problem(s):
    if s not in faults: faults.append(s)

func measure(s, pt, style = 0):
    return float(fonts[style].get_string_size(str(s),HORIZONTAL_ALIGNMENT_LEFT,-1,int(pt)).x)

# All text is live. Small caps are tracked per glyph, body text uses native font shaping.
func text(s, x, y, pt=22, col=CREAM, style=0, align=0., limit=0., outline=false, track=0.):
    s=str(s)
    if s=="": return
    var adv = measure(s,pt,style)
    if track != 0:
        adv=track*(s.length()-1)
        for c in s: adv+=measure(c,pt,style)
    var xx=roundf(x-align*adv)
    if audit and ((limit>0 and adv>limit+1) or xx<-.5 or xx+adv>1601 or y>901 or y<pt*.64):
        problem("text %d/%d at (%d,%d) %s" % [adv,limit,xx,y,s])
    var v = Vector2(xx,roundf(y))
    if track == 0:
        if outline: draw_string_outline(fonts[style],v,s,HORIZONTAL_ALIGNMENT_LEFT,-1,int(pt),4,Color(0,0,0,.70))
        draw_string(fonts[style],v,s,HORIZONTAL_ALIGNMENT_LEFT,-1,int(pt),col)
    else:
        for c in s:
            if outline: draw_string(fonts[style],v+Vector2(1,1),c,HORIZONTAL_ALIGNMENT_LEFT,-1,int(pt),Color(0,0,0,.88))
            draw_string(fonts[style],v,c,HORIZONTAL_ALIGNMENT_LEFT,-1,int(pt),col)
            v.x+=measure(c,pt,style)+track

func caps(s,x,y,tint=BRASS,size_px=16,align=0.,limit=0.,shadow=false,space=2.2):
    text(s.to_upper(),x,y,size_px,tint,BOLD,align,limit,shadow,space)

func lines_for(s,width,pt,style=0):
    var out = []
    for para in str(s).split("\n"):
        var row = ""
        for word in para.split(" ",false):
            var seq = row + (" " if row != "" else "") + word
            if row!="" and measure(seq,pt,style) > width:
                out.append(row)
                row=word
            else:
                row=seq
        out.append(row)
    return out

func para(s,x,y,width,pt=21,col=MUTED,style=0,lead=29,maximum=0,align=0.,shadow=false):
    var pieces = lines_for(s,width,pt,style)
    if audit and maximum>0 and pieces.size()>maximum: problem("rows %d/%d %s" % [pieces.size(),maximum,s])
    for t in pieces:
        text(t,x,y,pt,col,style,align,width,shadow)
        y+=lead
    return y

func line(x,y,x1,y1,col=THREAD,w=1.):
    draw_line(Vector2(x,y),Vector2(x1,y1),col,w,true)

func fade(x,y,w,h,top,bottom,vertical=true):
    var pts = PackedVector2Array([Vector2(x,y),Vector2(x+w,y),Vector2(x+w,y+h),Vector2(x,y+h)])
    var pigments = [top,top,bottom,bottom] if vertical else [top,bottom,bottom,top]
    draw_polygon(pts,PackedColorArray(pigments))

func glow(p,radius,base):
    for i in 12:
        var w = 1.-float(i)/12.
        draw_circle(p,radius*w,Color(base,base.a*.14*(1-w*.28)))

func edge(rect,cut=8.):
    var x=rect.position.x
    var y=rect.position.y
    var u=rect.end.x
    var v=rect.end.y
    return PackedVector2Array([Vector2(x+cut,y),Vector2(u-cut,y),Vector2(u,y+cut),Vector2(u,v-cut),
        Vector2(u-cut,v),Vector2(x+cut,v),Vector2(x,v-cut),Vector2(x,y+cut),Vector2(x+cut,y)])

func panel(rect,base=INK,stroke_col=THREAD,cut=8.,w=1.):
    var pts=edge(rect,cut)
    if base.a>0: draw_colored_polygon(pts,base)
    if stroke_col.a>0: draw_polyline(pts,stroke_col,w,true)

func jewel(x,y,r,col=BRASS,full=true):
    var pts=PackedVector2Array([Vector2(x,y-r),Vector2(x+r,y),Vector2(x,y+r),Vector2(x-r,y),Vector2(x,y-r)])
    if full: draw_colored_polygon(pts,col)
    else: draw_polyline(pts,col,1.3,true)

func rule(x,y,w,color=THREAD):
    var cx=x+w*.5
    line(x,y,cx-11,y,color)
    line(cx+11,y,x+w,y,color)
    jewel(cx,y,3.8,BRASS)
    jewel(cx+9,y,1.45,BRASS)
    jewel(cx-9,y,1.45,BRASS)

func folio(rect,accent=BRASS,cut=17):
    for amount in [15.,8.,3.]:
        panel(rect.grow(amount),Color(0,0,0,.17),Color.TRANSPARENT,cut+amount)
    panel(rect,Color("101716"),accent,cut,1.6)
    panel(rect.grow(-6),Color.TRANSPARENT,Color(accent,.42),cut-2,1.0)
    var a=rect.grow(-12)
    for dx in [-1,1]:
        for dy in [-1,1]:
            var x=a.position.x if dx==1 else a.end.x
            var y=a.position.y if dy==1 else a.end.y
            line(x+dx*24,y,x,y+dy*24,accent,1.)
            line(x+dx*14,y,x+dx*48,y,accent)
            line(x,y+dy*14,x,y+dy*48,accent)
            jewel(x+dx*7,y+dy*7,3.1,accent)
            jewel(x+dx*49,y,2,accent)
            jewel(x,y+dy*49,2,accent)

func seal(x,y,r,tint=BRASS):
    var p=Vector2(x,y)
    draw_circle(p,r,tint,false,1.6,true)
    draw_circle(p,r-4,Color(tint,.75),false,1,true)
    for v in [Vector2.LEFT,Vector2.UP,Vector2.RIGHT,Vector2.DOWN]:
        var a=p+v*r
        jewel(a.x,a.y,3.8,tint)
    for side in [-1.,1.]:
        var k=p+Vector2(side*r*.183,side*r*.135)
        var vec=Vector2(.44,-.54)*r
        var n=Vector2(.071,.061)*r
        draw_colored_polygon(PackedVector2Array([k-vec,k-n-.31*vec,k-n+.55*vec,k+vec,k+n+.34*vec,k+n-.46*vec]),CREAM)

func item_image(index,rect,modulate_color=Color.WHITE):
    var step=kit.get_width()*.25
    var margin=3.
    draws(kit,rect,Rect2((index%4)*step+margin,floori(index/4.)*step+margin,step-2*margin,step-2*margin),modulate_color)

func portrait(i,rect,tint=Color.WHITE):
    var w = faces.get_width()/3.
    var h = faces.get_height()
    var sw = minf(w-5,(h-42)*rect.size.aspect())
    var sh = sw/rect.size.aspect()
    var start_y = clampf(h*.435-sh*.5,12.,h-sh)
    draws(faces,rect,Rect2((i+.5)*w-sw*.5,start_y,sw,sh),tint)

func draws(texture,rect,source,tint=Color.WHITE):
    draw_texture_rect_region(texture,rect,source,tint,false,true)

func hit(key,area,tip="",enabled=true):
    if audit:
        if not Rect2(0,0,W,H).encloses(area): problem("bounds "+key+" "+str(area))
        for t in targets:
            if t.id==key: problem("duplicate "+key)
            if t.area.grow(-1).intersects(area.grow(-1)): problem("overlap "+key+" "+t.id)
    targets.append({"id":key,"area":area,"tip":tip,"enabled":enabled})
    var hover = area.has_point(mouse) if focus_key=="" else focus_key==key
    if hover:
        hot=key
        hint=tip
    return hover and enabled

func button(key,title,area,tip="",mode="normal",active=true,pt=21,sub=""):
    var over=hit(key,area,tip,active)
    var tone=ALERT if mode=="red" else MINT if mode=="green" else BRASS
    var fg=CREAM
    var bg=Color("202724")
    var rim=Color(tone,.57)
    if mode=="primary":
        bg=Color("cfad73");fg=Color("161d1b");rim=Color("efd396")
    elif mode=="green": bg=Color("25433b")
    elif mode=="red": bg=Color("412a24")
    if not active:
        bg=Color("191d1b"); fg=FAINT; rim=Color(THREAD,.7)
    if over:
        rim=CREAM;bg=bg.lightened(.14)
    panel(area,bg,rim,8.,1.45 if over else 1.04)
    if active and mode=="primary":
        panel(area.grow(-4.),Color.TRANSPARENT,Color(INK,.34),6.,.94)
    var p=area.get_center()
    text(title,p.x,p.y+pt*.34-(10 if sub!="" else 0),pt,fg,BOLD,.5,area.size.x-17)
    if sub!="":text(sub,p.x,p.y+21,16,Color("38301e") if mode=="primary" else MUTED,TEXT,.5,area.size.x-15)
    if over and focus_key=="": line(p.x-15,area.end.y-5,p.x+15,area.end.y-5,rim,1.85)

func tag(text_key,x,y,span=32,shade=BRASS):
    panel(Rect2(x,y,span,25),Color("101615"),Color(shade,.61),3)
    text(text_key,x+span/2.,y+18,15,shade,BOLD,.5,span-4)

func cross(key,x,y):
    var hover=hit(key,Rect2(x-26,y-26,52,52),"Закрыть  ·  Esc")
    var tint=CREAM if hover else BRASS
    draw_circle(Vector2(x,y),21,Color("252a24") if hover else INK)
    draw_circle(Vector2(x,y),21,Color(tint,.8),false,1.3,true)
    line(x-8,y-8,x+8,y+8,tint,2.2)
    line(x-8,y+8,x+8,y-8,tint,2.2)

func can_flow():
    return sheet=="" and not ask_reset and not trip.city() and trip.phase not in ["danger","hurt","complete","route"]

func measure_row(a,b,x,y,width,key_tint=MUTED,tint=CREAM):
    text(a,x,y,20,key_tint,TEXT,0,width-90)
    text(b,x+width,y,21,tint,BOLD,1.,width-93)
    if audit and measure(a,20)+measure(b,21,BOLD)+14>width:problem("row "+a+" | "+b)
