extends "res://paint.gd"
const MOSS=Color("78e1be")
const HOT=Color("ff8566")
const SKY=Color("90d7fa")
const SUN=Color("f9d37d")
const RUST=Color("ed744f")
const SMOKE=Color("0d1718f4")
const GREEN=Color("213d33")
const RUBY=Color("502a24")
const TAU32=TAU/32.
var s
var preview={}
var hovered=-1
var here=Vector2.ZERO
var page=0
var log_offset=0
var rays=[]
var rays_key=""
var pointer_over=false

func setup(view):
    game=view
    s=view.sim
    setup_fonts()
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

func find_hit(q):
    for i in range(targets.size()-1,-1,-1):
        if targets[i].area.has_point(q):return targets[i]
    return {}

func softrect(r,color):
    draw_rect(r,color)

func bar(r,factor,col,base=Color("091112")):
    draw_rect(r,base)
    if factor>.001:draw_rect(Rect2(r.position,Vector2(r.size.x*minf(1.,factor),r.size.y)),col)

func approx_hull(q,r,first=Vector2.RIGHT,sweep=TAU,steps=40,clip=false):
    var pts=PackedVector2Array()
    for i in steps+1:
        var v=first.rotated(sweep*(float(i)/steps-.5))
        var end=q+v*r
        if clip and not s.g.ray(q,end):
            var a=q
            for j in range(1,21):
                var probe=q+v*r*j/20.
                if not s.g.ray(q,probe):break
                a=probe
            end=a
        pts.append(game.screen(end,.06))
    return pts

func band(q,r,c,fill=.07,thick=1.6,first=Vector2.RIGHT,sweep=TAU,clip=false):
    var pts=approx_hull(q,r,first,sweep,48,clip)
    if sweep<TAU-.001:
        pts.insert(0,game.screen(q,.06))
        pts.append(pts[0])
    if fill>.0:
        var center=game.screen(q,.06)
        for k in pts.size()-1:
            var a=pts[k]-center
            var b=pts[k+1]-center
            if absf(a.cross(b))<.2:continue
            draw_colored_polygon(PackedVector2Array([center,pts[k],pts[k+1]]),Color(c,fill))
    draw_polyline(pts,c,thick,true)

func caption(label,at,tint=CREAM,pt=17):
    var w=measure(label,pt,BOLD)+22
    var x=clampf(at.x,w*.5+4,1596-w*.5)
    var y=at.y
    if y<113 or y>702:return
    panel(Rect2(x-w*.5,y-14,w,28),Color("0b1515e6"),Color(tint,.54),6,1.)
    text(label,x,y+6,pt,tint,BOLD,.5)

func actor_pos(id,h=.08):
    return game.screen(game.poses[id].pos,h)

func active_walk(u):
    if u.mp<=.05 or u.work:return
    # Radial outline of unobstructed ground. The precise routed cost is in preview.
    var key=str(s.rev,"/",u.id,"/",u.mp)
    if key!=rays_key:
        rays_key=key
        rays.clear()
        for i in 76:
            var dir=Vector2.RIGHT.rotated(TAU*i/76.)
            var lo=0.
            var hi=u.mp
            if s.map.shore(u.pos+dir*hi) and s.g.clear(u.pos,u.pos+dir*hi):lo=hi
            else:
                for step in 7:
                    var mid=(lo+hi)*.5
                    if s.map.shore(u.pos+dir*mid) and s.g.clear(u.pos,u.pos+dir*mid):lo=mid
                    else:hi=mid
            rays.append(u.pos+dir*lo)
    var line_pts=PackedVector2Array()
    for q in rays:line_pts.append(game.screen(q,.06))
    line_pts.append(line_pts[0])
    draw_polyline(line_pts,Color(MOSS,.56),1.8,true)
    for k in range(0,line_pts.size()-1,4):draw_circle(line_pts[k],1.65,MOSS)

func build_preview():
    preview={}
    hovered=-1
    here=Vector2.INF
    pointer_over=false
    if game.modal!="" or game.freeze or s.phase=="over" or s.prompt:return
    var t=find_hit(mouse)
    if t:
        pointer_over=true
        if t.id.begins_with("unit_"):hovered=int(t.id.substr(5))
    if not pointer_over and Rect2(0,115,1600,598).has_point(mouse):
        hovered=game.at_actor(mouse,true)
        here=game.point(mouse)
    if hovered>=0:here=s.units[hovered].pos
    if not here.is_finite() or game.locked() or s.active<0 or s.active>=6:return
    var u=s.units[s.active]
    var verb=game.mode
    if verb in ["delay","borrow"]:return
    if s.phase=="setup" and (hovered>=0 or s.formation==1):return
    if s.phase=="fight" and not game.manual():return
    if verb=="":
        if hovered>=6:verb="attack"
        elif hovered>=0:
            if not s.alive(hovered):verb="aid"
            else:return
        else:verb="walk"
    preview=s.plan(u.id,verb,here,hovered)

func render_ground():
    var u=s.units[s.active] if s.active>=0 else null
    if s.phase=="setup" and not s.formation:
        band(s.map.at(0.,4.),5.8,Color(MOSS,.53),.036,1.35)
    if not game.locked() and game.manual() and u:
        if game.mode in ["","attack","tech","bandage","face","watch"]:
            active_walk(u)
        if game.mode in ["tech","attack","bandage"]:
            var r=s.DIST[u.id] if game.mode=="attack" else (s.RANGE[u.id] if game.mode=="tech" else 2.6)
            band(u.pos,r,Color(SKY,.78),.038,1.45,Vector2.RIGHT,TAU,true)
        if here.is_finite() and here.distance_to(u.pos)>.1:
            if game.mode=="watch":band(u.pos,s.DIST[u.id],SUN,.11,2.,u.pos.direction_to(here),acos(.64)*2.,true)
            if game.mode=="face":band(u.pos,s.GUARD_DIST,MOSS,.11,2.,u.pos.direction_to(here),PI)
            if game.mode=="tech" and u.id==4 and hovered>=6:band(here,2.8,SKY,.13,2.)
    for a in s.units:
        if not s.alive(a.id):continue
        var item=game.poses[a.id]
        if a.watch!=Vector2.ZERO and not game.movement:
            band(item.pos,s.DIST[a.id],Color(SUN,.7),.044,1.6,a.watch,acos(.64)*2.,true)
        if a.wind:
            band(a.aim,a.radius,Color(HOT,.96),.11,2.7)
            var hit=game.screen(a.aim)
            draw_dashed_line(actor_pos(a.id),hit,Color(HOT,.67),2.1,9.)
            draw_line(hit+Vector2(-7,-7),hit+Vector2(7,7),HOT,2.6,true)
            draw_line(hit+Vector2(7,-7),hit+Vector2(-7,7),HOT,2.6,true)
        if a.id<2 and a.rp>0:
            var main=a.id==s.active or a.id==hovered or game.show_names
            var arc=approx_hull(item.pos,1.15,a.guard_dir,PI*.78,18)
            draw_polyline(arc,MOSS if main else Color(MOSS,.68),3.,true)
            if main and not game.locked():
                band(a.pos,s.GUARD_DIST,Color(MOSS,.62),.036,1.6)
                for f in s.units.slice(0,6):
                    if a.id!=f.id and s.alive(f.id) and s.covers(a,f.pos):
                        var p=actor_pos(f.id)
                        draw_dashed_line(actor_pos(a.id),p,Color(MOSS,.57),1.5,6.)
                        jewel(p.x,p.y+10,5,MOSS)
        if a.id>=6 and a.id==hovered:
            band(item.pos,s.DIST[a.id],Color(HOT,.78),.037,1.5,Vector2.RIGHT,TAU,true)
        if a.id==hovered:
            band(item.pos,.88,HOT if a.id>=6 else SUN,.058,2.)
    if s.retreating or game.modal=="withdraw_menu":
        band(s.map.exit_at,s.BEACON,MOSS,.12,2.)
        caption("К выходу",game.screen(s.map.exit_at)+Vector2(0,32),MOSS)
    if preview and u:
        var path=preview.path
        if path:
            var current=actor_pos(u.id)
            var c=MOSS if preview.ok else HOT
            if preview.risk:c=SUN
            for q in path:
                var next=game.screen(q,.1)
                draw_line(current,next,Color("141212ab"),5.,true)
                draw_dashed_line(current,next,c,2.8,9.)
                current=next
            draw_circle(current,7,Color(c,.45))
            draw_circle(current,8,c,false,2.2,true)
            if preview.verb=="walk":caption("%.1f м"%preview.length,current+Vector2(0,26),c)
        if hovered>=0 and preview.verb in ["tech","attack","bandage","aid"]:
            var start=game.screen(path[-1],1.) if path else actor_pos(u.id,1.)
            draw_dashed_line(start,actor_pos(hovered,1.),SUN if preview.ok else HOT,2.,7.)
        if preview.verb=="walk" and preview.ok and s.phase=="fight":
            for f in s.units.slice(6):
                if s.alive(f.id) and f.pos.distance_to(here)<=s.DIST[u.id] and s.g.ray(here,f.pos):
                    draw_dashed_line(game.screen(here),actor_pos(f.id),Color(SUN,.43),1.4,6.)

func labels():
    if s.phase=="over":return
    var vein=game.screen(s.map.vein,.82)
    if vein.y>122 and vein.y<680 and s.mined<3:
        caption("Жила",vein+Vector2(111,-10),SUN,16)
    for u in game.poses:
        if u.gone or (u.hp<=0 and u.id>=6):continue
        var foe=u.id>=6
        var head=game.screen(u.pos,2.15 if not foe else (1.87 if u.kind=="brute" else 1.53))
        var base=game.screen(u.pos,.21)
        if head.y<106 or head.y>686 or head.x<39 or head.x>1561:continue
        if not u.hp:
            caption("+  "+u.name,base,ALERT)
            continue
        var col=HOT if foe else PERSON[u.id]
        var emph=u.id in [s.active,hovered]
        var w=65 if emph else 50
        var r=Rect2(roundf(head.x-w*.5),roundf(head.y)-6,w,7)
        softrect(r.grow(1.7),Color("0e1717"))
        bar(r,float(u.hp)/u.max_hp,col)
        if emph:draw_rect(r.grow(2),CREAM,false,1.)
        var marker=""
        if u.work:marker="  %d/3"%s.mined
        if u.pin or u.locked:marker="  *"
        if u.watch!=Vector2.ZERO:marker="  ◇"
        if u.wind>0.:marker="  !"
        var danger=false
        if not foe and s.phase=="fight":
            for caster in s.units.slice(6):
                if caster.wind and caster.aim.distance_to(u.pos)<=caster.radius and s.g.ray(caster.aim,u.pos):
                    danger=true
                    break
        if danger:marker+="  !"
        if emph or game.show_names or u.wind>0. or u.work or marker!="" or s.phase=="setup":
            var name_tag=u.name+marker
            if emph and s.phase!="setup":name_tag+="  "+str(u.hp)
            var px=16 if not emph else 18
            var tw=measure(name_tag,px,BOLD)
            if head.x>tw*.5+4. and head.x<1596-tw*.5 and head.y>134:
                panel(Rect2(head.x-tw*.5-5,head.y-31,tw+10,23),Color("64221bf2") if danger else Color("0d1616ce"),HOT if danger else Color.TRANSPARENT,4)
                text(name_tag,head.x,head.y-13,px,CREAM if emph else col.lightened(.18),BOLD,.5,0,true)
        if s.active==u.id:
            jewel(head.x,head.y-42,6,SUN)
        if s.phase=="fight" and u.id<2 and u.rp:
            for k in u.rp:jewel(head.x+(k-(u.rp-1)*.5)*10,head.y+6,3.8,MOSS)
    for fx in game.floats:
        var pix=game.screen(fx.pos,1.)-Vector2(0,43+fx.age*47.)
        if Rect2(90,145,1420,515).has_point(pix):text(fx.text,pix.x,pix.y,22,Color(fx.color,clampf((1.17-fx.age)*2.1,0.,1.)),BOLD,.5,0,true)

func prompt_line():
    if game.banner_time>0:return game.banner
    if game.mode in ["delay","borrow"] and s.active>=0 and hovered>=0 and s.can_wait(s.active,hovered):
        var id=s.active
        var position=s.order.duplicate()
        position.erase(id)
        position.insert(position.find(hovered)+1,id)
        var next_pos=s.order.find(id)+1 if game.mode=="borrow" else position.find(id)+1
        return "%s  ·  после «%s»  ·  останется %d ОД, %.1f м  ·  в следующем раунде место %d"%[s.name_of(id),s.name_of(hovered),s.units[id].ap,s.units[id].mp,next_pos]
    if hint!="":return hint
    if s.phase=="over":return ""
    if s.phase=="setup":
        if hovered>=0:return unit_tip(s.units[hovered])
        if s.formation:return "Засада  ·  перестроение закрыто. В первом раунде нет обычных реакций."
        return "Выберите искателя и укажите место для караула. Тала добывает у скалы."
    if game.locked() or not game.manual():return s.note
    var a=s.units[s.active]
    if a.work and a.ap==2 and game.mode=="":return "Тала у жилы. Пробел  ·  продолжить работу, E  ·  взять лук."
    if game.mode in ["delay","borrow"]:return "Укажите на шкале, после кого продолжить. Золотые рамки отмечают доступные места."
    if preview:
        if not preview.ok:return preview.reason
        if preview.verb=="walk":
            if preview.risk:
                var msg="Выход из контакта  ·  атак вдогонку: %d. "%preview.risk.size()
                var shield=s.best_block(preview.risk[0],a.id)
                return msg+("Может прикрыть "+s.name_of(shield)+". Рывок безопасен." if shield>=0 else "Рывок позволит уйти без удара.")
            var covered=[]
            for shield in s.units.slice(0,2):
                if shield.id!=a.id and s.covers(shield,here):covered.append(shield.name)
            var tail="  ·  рядом щит: "+", ".join(covered) if covered else ""
            if a.id<=1 and a.rp:
                covered.clear()
                for v in s.units.slice(0,6):
                    if v.id!=a.id and s.alive(v.id) and v.pos.distance_to(here)<=s.GUARD_DIST and s.g.ray(here,v.pos):covered.append(v.name)
                tail="  ·  в радиусе щита: "+", ".join(covered) if covered else "  ·  щит прикроет только вас"
            for f in s.units:
                if f.wind and here.distance_to(f.aim)<=f.radius:tail="  ·  здесь ударит звонарь!"
            return "Путь %.1f м  ·  останется %.1f м  ·  %d ОД%s"%[preview.length,a.mp-preview.length,a.ap,tail]
        if preview.verb in ["attack","tech","aid","bandage"]:
            var msg="Восстановление" if hovered<6 else "Урон"
            var extra="  ·  выход из контакта!" if preview.risk else ""
            return "%s   ·   %s %d   ·   %d ОД   ·   шаг %.1f м%s"%[s.name_of(hovered),msg,preview.damage if preview.damage else 32,preview.cost,preview.length,extra]
        if preview.verb=="watch":return "Золотой сектор  ·  первый вошедший враг получит удар и остановится."
        if preview.verb=="face":return "Укажите сторону угрозы. Щит закрывает ближайших от атак спереди."
    if hovered>=0:return unit_tip(s.units[hovered])
    if a.work:return "Продолжите добычу или отзовите Талу, чтобы взять лук."
    return "ЛКМ  ·  идти или атаковать      ПКМ  ·  осмотреть или отменить      Пробел  ·  закончить ход"

func unit_tip(u):
    if u.hp<=0:return u.name+" без сил"
    if u.id>=6:
        if u.wind:return u.name+" ударит в отмеченный круг в начале своего хода. Щит от площади не спасёт."
        return "%s  ·  %d/%d здоровья  ·  урон %d  ·  дальность %.1f м  ·  ПКМ подробнее"%[u.name,u.hp,u.max_hp,s.DMG[u.id],s.DIST[u.id]]
    if s.phase=="fight" and game.mode in ["delay","borrow"] and s.active>=0 and s.active<6:
        return "Ждать за "+u.name
    return "%s  ·  %s  ·  %d/%d здоровья  ·  шаг %.1f м  ·  ПКМ подробнее"%[u.name,s.ROLES[u.id],u.hp,u.max_hp,s.STRIDE[u.id]]
