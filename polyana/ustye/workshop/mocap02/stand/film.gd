extends Control
## Compare the actual shutter images to both the network and the independent depth test.
const Actor=preload("res://actor.gd")
var stamp=""
var data
var movie:FileAccess
var textures:Array=[]
var meta=Actor.read_json("res://data/points.json")
var panels=3
var pixels=448
var frame_idx=-1
var phase=0.
var mode=""
var markers=true
var ideal=false
var ver=""
var clip=""
const TEXT=Color("f1f3ea")
const FAINT=Color("9fb1bf")
const MINT=Color("61e5c4")
const AMBER=Color("ffc26e")
const BAD=Color("ff7575")
const TITLES=["Анфас","Справа","Сзади слева, сверху"]
const BG=Color("222730")

func setup(version:String,name_k:String,case_k:String,frame:float):
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    pixels=365 if case_k in ["small","budget"] else 448
    panels=3 if case_k in ["trio","budget"] else 2
    mode=case_k
    ver=version
    clip=name_k
    var path="res://data/"+ver+"/"+clip+"_"+str(pixels)
    if path!=stamp:
        stamp=path
        data=JSON.parse_string(FileAccess.get_file_as_string(path+".json"))
        assert(data is Array and not data.is_empty())
        movie=FileAccess.open(path+".dat",FileAccess.READ)
        assert(movie)
        frame_idx=-1
    phase=frame
    var tick=clampi(roundi(frame),0,data.size()-1)
    if tick!=frame_idx:
        textures.clear()
        frame_idx=tick
        for rec in data[tick]:
            movie.seek(int(rec.start))
            var img=Image.new()
            var error=img.load_png_from_buffer(movie.get_buffer(int(rec.bytes)))
            assert(error==OK and img.get_width()==pixels)
            textures.append(ImageTexture.create_from_image(img))
    queue_redraw()

func txt(p:Vector2,s:String,sz:int,col:Color=TEXT):
    draw_string(ThemeDB.fallback_font,p,s,HORIZONTAL_ALIGNMENT_LEFT,-1,sz,col)

func cross_at(p:Vector2,col:Color):
    draw_line(p-Vector2(4,4),p+Vector2(4,4),col,2,true)
    draw_line(p-Vector2(-4,4),p+Vector2(-4,4),col,2,true)

func _draw():
    if textures.size()!=3:return
    var oracle=mode in ["perfect","occ"]
    for j in 3:
        var left=16.+620.*j
        var region=Rect2(left,48.,602.,436.)
        draw_rect(region,BG)
        var rect=Rect2(left+83.,48.,436.,436.)
        draw_texture_rect(textures[j],rect,false)
        txt(Vector2(left+4.,32.),TITLES[j],23)
        var live=j<panels
        txt(Vector2(left+435.,30.),"В расчёте" if live else "Контроль",19,MINT if live else FAINT)
        var q=data[frame_idx][j]
        var hits=0
        var wrong=0
        var possible=0
        for k in 56:
            if mode=="anchors" and not meta.selected[k]:continue
            var truth=bool(q.vis[k])
            var seen=bool(q.seen[k])
            if oracle:seen=mode=="perfect" or truth
            if truth:possible+=1
            if truth and seen:hits+=1
            if not truth and seen:wrong+=1
            var uv=q.truth[k] if oracle else q.uv[k]
            var point=rect.position+Vector2(uv[0],uv[1])*rect.size.x/pixels
            var gt=rect.position+Vector2(q.truth[k][0],q.truth[k][1])*rect.size.x/pixels
            if not markers:continue
            if ideal:
                if point.distance_to(gt)>3.:draw_line(point,gt,Color(TEXT,.6),1.,true)
                cross_at(gt,TEXT)
            if seen:
                draw_circle(point,4.2,Color("111820"))
                draw_circle(point,2.7,MINT if truth else BAD)
            elif mode not in ["seen","occ"]:
                draw_arc(point,3.8,0.,TAU,12,AMBER,1.8,true)
            else:
                cross_at(gt,AMBER)
        txt(Vector2(left+14.,78.),str(pixels)+" × "+str(pixels),17,FAINT)
        txt(Vector2(left+14.,462.),"Видимые  %d из %d     Скрытые среди принятых  %d"%[hits,possible,wrong],18)
    var s="Целый кадр %d   ·   %s   ·   R на анфасе слева"%[frame_idx,ver]
    txt(Vector2(22,524),s,19)
    txt(Vector2(635,524),"●  Видно",19,MINT)
    txt(Vector2(785,524),"●  Закрыто",19,BAD)
    txt(Vector2(965,524),"×  Пропуск" if mode in ["seen","occ"] else "○  Оценка скрытой точки",19,AMBER)
    txt(Vector2(1310,524),"B  Метки      T  Эталон      I  Вернуться",18,FAINT)
