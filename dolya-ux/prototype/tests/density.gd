# A layout-only stress plate. Extra names are diagram labels, never an input to the three-person story.
extends Node2D
var h
var count=6
const NAMES=["Радан","Тала","Вея","Яр","Рута","Ива","Олеш","Клин","Сава","Тимка"]
const JOBS=["Щит","След","Свет","Трос","Пост","Оберег","Дозор","Крепь","Помощь","Лаз"]
const IMAGES=[0,0,0,14,3,9,5,7,11,4]
func _draw():
    var b=Vector2(29,176 if count==10 else 208)
    var step=62. if count==10 else 83.
    var side=54. if count==10 else 72.
    for i in count:
        var y=b.y+i*step
        var accent=h.PERSON[i] if i<3 else h.BRASS.lerp(h.MINT,(i%5)*.24)
        if i==8:accent=h.ALERT
        var cell=Rect2(b.x,y,side,side)
        var span=side+130
        draw_rect(Rect2(b.x-6,y-3,span,side+6),Color("0c1517d8"))
        if i<3:
            var w=h.faces.get_width()/3.
            draw_texture_rect_region(h.faces,cell,Rect2(w*i,107,w,w))
        else:
            var w=h.garment.get_width()*.25
            var k=IMAGES[i]
            draw_texture_rect_region(h.garment,cell,Rect2(w*(k%4)+3,w*floori(k/4.)+3,w-6,w-6))
        draw_rect(cell,accent,false,1.36,true)
        var xp=b.x+side+10
        draw_string(h.fonts[h.BOLD],Vector2(xp,y+19),NAMES[i],0,-1,18,accent)
        draw_string(h.fonts[h.TEXT],Vector2(xp,y+38),JOBS[i],0,-1,16,h.MUTED)
        draw_string(h.fonts[h.TEXT],Vector2(xp+89,y+19),str((i+1)%10),0,-1,15,h.FAINT)
        var width=98.
        var ratio=.22 if i==8 else 1.-.094*(i%4)
        var bottom=y+side
        draw_line(Vector2(xp,bottom-8),Vector2(xp+width,bottom-8),Color("5f3228"),4)
        draw_line(Vector2(xp,bottom-8),Vector2(xp+width*ratio,bottom-8),Color("da735c"),4)
        draw_line(Vector2(xp,bottom-2),Vector2(xp+width*(.87-.05*i),bottom-2),h.MINT,2)
