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
const PERSON = [Color("e0b56d"),Color("6bc6c3"),Color("e5a283"),Color("abce86"),Color("c4add6"),Color("8fb5e3")]
const TEXT = 0
const SERIF = 1
const BOLD = 2
const ITALIC = 3
var fonts = []
var faces = preload("res://ui/faces.png")
var kit = preload("res://ui/kit.png")
var parchment=preload("res://ui/paper.webp")
var panorama=preload("res://ui/ustye.png")
var companions=preload("res://ui/companions.png")
var garment=preload("res://ui/gear.webp")
var hot=""
var focus_key=""
var targets=[]
var faults=[]
var audit=false
var mouse=Vector2(-1,-1)
var hint=""
var game
var ledger
var trip
var sheet=""
var selected=0
var shop="lift"
var note=""
var life=0.
var inv_id="rare"
var log_view=false

func gear_tex(idx,rect):
    var dw=garment.get_width()*.25
    draws(garment,rect,Rect2((idx%4)*dw+3.,floori(idx/4.)*dw+3.,dw-6.,dw-6.))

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
    if top.a==0:top=Color(bottom,0.)
    if bottom.a==0:bottom=Color(top,0.)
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
    var atlas=faces if i in [0,3,4] else companions
    i=[0,0,1,1,2,2][i]
    var w=atlas.get_width()/3.
    var h=atlas.get_height()
    var sw = minf(w-5,(h-42)*rect.size.aspect())
    var sh = sw/rect.size.aspect()
    var start_y = clampf(h*.435-sh*.5,12.,h-sh)
    draws(atlas,rect,Rect2((i+.5)*w-sw*.5,start_y,sw,sh),tint)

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

func feedback(s):
    note=s
    life=3.
    queue_redraw()
