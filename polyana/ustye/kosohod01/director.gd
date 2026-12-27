extends SceneTree
## Film two actual 3D views with a single timeline. No animation by image interpolation.
const Bay=preload("res://bay.gd")
var panes=[]
var hero
var sub
var detail
var marks=[]
var phase
var timecode
var bar
var layer
var insert
var window_box
var cap
var number:=0
var sec:=0.
var previous:=-1
var output:String
var chapters=[
    [5.,"Осыпник","01   /   ЩИТ НАД ГЛАЗАМИ","Общий вид   ·   одна поза, одна камера","Исходник","Под коркой"],
    [4.,"Боковой ход","03   /   ОСЫПНИК","Два шага, торможение и взмах   ·   1×","Исходник","Новая форма"],
    [4.,"Рабочая кромка","04   /   ОСЫПНИК","Стёртая лопата и два ряда зубцов   ·   0,4×","Лопата справа у зверя",""],
    [4.,"Под осыпью","05   /   ЗАСАДА","Дуга в пыли остаётся перед укрытием   ·   1×","Осыпник",""],
    [6.,"Дуга взмаха","06   /   ЗАСАДА","Подсветка показывает путь лопаты с запасом 23 см   ·   ⅓×","Осыпник",""],
    [4.,"На расстоянии","07   /   ОСЫПНИК","Высота поля 16 м   ·   два повтора, 1×","Осыпник",""],
    [4.,"Дальний план","08   /   ОСЫПНИК","Высота поля 32 м   ·   два повтора, 1×","Осыпник",""],
    [5.,"Перевозчик","09   /   ПОДНЯТЫЙ КРЮК","Холодный щит и светлый подвижный палец","Исходник","Мокрый камень"],
    [4.,"У стока","11   /   ПЕРЕВОЗЧИК","Боковой ход, остановка и захват   ·   1×","Исходник","Новая форма"],
    [6.4,"Захват ремня","12   /   ПЕРЕВОЗЧИК","Камера следует за ладонью   ·   ¼×","Контрольная полоска",""],
    [4.,"В свете факела","13   /   МАТЕРИАЛ","Два варианта на одной сетке   ·   0,4×","Светлые жилы","Мокрый камень"],
    [5.,"Косоходы","14   /   ДОЛЯ ИСКАТЕЛЯ","Один масштаб   ·   0,32×","Осыпник","Перевозчик"],
    [3.5,"Под плитой","02   /   ОСЫПНИК","Два светлых включения и глаза в тени щита","Крупный план",""],
    [3.5,"Мокрый камень","10   /   ПЕРЕВОЗЧИК","Чешуйки сланца и потёртая кромка","Крупный план",""]
]

func _initialize():
    go.call_deferred()

func rect(x,y,w,h,c):
    var r=ColorRect.new()
    r.position=Vector2(x,y)
    r.size=Vector2(w,h)
    r.color=Color(c)
    layer.add_child(r)
    return r

func txt(x,y,w,h,sz,tint,right=false):
    var t=Label.new()
    layer.add_child(t)
    t.position=Vector2(x,y)
    t.size=Vector2(w,h)
    t.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    t.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT if right else HORIZONTAL_ALIGNMENT_LEFT
    t.add_theme_font_size_override("font_size",sz)
    t.add_theme_color_override("font_color",Color(tint))
    return t

func init_scene():
    root.content_scale_mode=Window.CONTENT_SCALE_MODE_DISABLED
    layer=Control.new()
    root.add_child(layer)
    layer.size=Vector2(1920,1080)
    rect(0,0,1920,1080,"111b20")
    for i in 2:
        var pane=SubViewportContainer.new()
        layer.add_child(pane)
        pane.stretch=true
        var vp=SubViewport.new()
        vp.own_world_3d=true
        vp.msaa_3d=Viewport.MSAA_4X
        vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
        pane.add_child(vp)
        var bay=Bay.new()
        vp.add_child(bay)
        panes.append([pane,bay])
    rect(0,0,1920,115,"0e181df5")
    rect(0,115,1920,1,"3c4b50")
    rect(0,966,1920,114,"0e181df7")
    rect(0,965,1920,1,"435157")
    rect(48,34,4,50,"e9b579")
    hero=txt(76,17,820,80,40,"f5efdf")
    sub=txt(928,22,938,74,22,"efbc7c",true)
    detail=txt(52,987,1420,62,26,"c3cdcb")
    timecode=txt(1472,987,396,62,23,"f9c98d",true)
    for i in 2:
        marks.append(txt(53+i*963,139,848,49,26,"a7cfc3" if i==0 else "ffcf8e"))
    phase=txt(1355,879,514,55,26,"ffda98",true)
    bar=rect(0,1074,1,6,"e5ac65")
    window_box=rect(1192,477,682,451,"132126ee")
    insert=TextureRect.new()
    insert.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    insert.position=Vector2(1203,488)
    insert.size=Vector2(660,390)
    layer.add_child(insert)
    cap=txt(1214,881,624,43,21,"ffdb99")

func chain(b,t):
    b.holder.position.x=b.scale_m*(0. if t<1. else -.32 if t<2. else -.64 if t<2.4 else -.7253333333333)
    if t<2.:b.at_time("Sidestep",fmod(t,1.))
    elif t<2.4:b.at_time("Brake",t-2.)
    else:b.at_time("Sweep" if b.key=="K01" else "Snatch",t-2.4)

func pose(ch,t):
    var r=chapters[ch]
    var pair=r[5]!=""
    var u=t/r[0]
    var wave=.5-.5*cos(u*PI)
    var fresh=previous!=ch
    if fresh:
        for widget in [insert,window_box,cap]:widget.visible=ch in [5,6]
        if ch in [5,6]:
            var tile=AtlasTexture.new()
            tile.atlas=panes[0][0].get_child(0).get_texture()
            tile.region=Rect2(828,462,264,156) if ch==5 else Rect2(894,501,132,78)
            insert.texture=tile
            cap.text="Тот же кадр    /    увеличение в 2,5 раза" if ch==5 else "Тот же кадр    /    увеличение в 5 раз"
        hero.text=r[1]
        sub.text=r[2]
        detail.text=r[3]
        phase.text=""
        panes[1][0].visible=pair
        for i in 2:
            var panel=panes[i][0]
            panel.size=Vector2(957 if pair else 1920,1080)
            panel.position=Vector2(i*963,0)
            marks[i].text=r[4+i] if pair else ""
            if not pair and i==1:continue
            var b=panes[i][1]
            var code="K01" if ch<7 or ch==12 or (ch==11 and i==0) else "F03"
            var suffix="G" if i or not pair or ch==11 else ("B" if ch==10 else "O")
            b.mount(code+suffix)
            b.light_set(ch==10)
            b.material_set("pbr")
            b.show_terrain=ch in [3,4,5,6,8]
            b.show_belt=ch in [8,9]
            b.holder.position=Vector3.ZERO
    for i in (2 if pair else 1):
        var b=panes[i][1]
        var focus=Vector3(0,.438,.23)
        var span=3.36
        var az=-26.
        var el=26.
        var anim="Sweep" if b.key=="K01" else "Snatch"
        var at=0.
        b.show_area=false
        match ch:
            0:
                az=-37.+60.*wave
                el=18.+24.*wave
                span=3.35
            1,8:
                focus.x=-.36*b.scale_m
                span=4.47
                az=-26.
                el=33.
            2:
                at=t*.4
                el=24.-12.*wave
                az=-34.+17.*wave
                span=1.13
            3:
                at=clampf(t-1.28,0.,1.9)
                anim="Ambush"
                span=4.25
                az=-16.
                el=49.
                phase.text="След" if at<=.3 else "Выход" if at<.7 else "Взвод" if at<1.1 else "Взмах" if at<1.5 else ""
            4:
                at=minf(1.9,t/3.)
                span=4.05
                az=-14.
                el=54.
                anim="Ambush"
                b.show_area=at>.68 and at<=1.5
                phase.text="Покой" if at<=.3 else "Выход" if at<.7 else "Взвод" if at<=1.1 else "Удар" if at<=1.5 else "Возврат"
            5,6:
                at=minf(1.9,fmod(t,2.))
                span=16. if ch==5 else 32.
                az=-16.
                el=49. if ch==5 else 54.
                anim="Ambush"
            7:
                az=-56.+56.*wave
                el=17.+19.*wave
                span=3.29
                focus.y=.489
            9:
                at=t*.25
                az=-41.
                el=10.
                span=1.07
                phase.text="Зажим" if at>=.7 and at<=.8 else ("Тяга" if at>.8 and at<=1.167 else "")
            10:
                at=t*.4
                span=3.41
                az=-38.+wave*24.
                el=23.+wave*8.
            12,13:
                az=-18.+33.*wave
                el=40.-29.*wave if ch==12 else 16.+26.*wave
                span=1.09-.35*wave if ch==12 else .83+.38*wave
                focus=Vector3(0,.438,.25+.18*wave) if ch==12 else Vector3(0,.402,.38-.22*wave)
            11:
                at=t*.32
                span=3.52
                az=-31.+8.*wave
                el=22.+12.*wave
        if ch in [1,8]:chain(b,t)
        else:b.at_time(anim,at)
        if ch==9 or ch==2:
            var bone=b.rig.find_bone("palm.R")
            var jaw=b.rig.global_transform*b.rig.get_bone_global_pose(bone)
            var aim=Vector3(-.395,.145,.59) if ch==2 else Vector3(-.543,.736,.433)
            focus=jaw*(b.rig.get_bone_global_rest(bone).affine_inverse()*aim)
        b.camera_set(focus,az,el,span)
    bar.size.x=1920.*u
    timecode.text=("ДВИЖЕНИЕ    %.2f с"%at_time(ch,t)).replace(".",",") if ch not in [0,7,12,13] else "ОБЗОР ФОРМЫ"
    previous=ch

func at_time(ch,t):
    match ch:
        2,10:return t*.4
        3:return clampf(t-1.28,0.,1.9)
        4:return minf(1.9,t/3.)
        5,6:return minf(1.9,fmod(t,2.))
        9:return t*.25
        11:return t*.32
    return t

func go():
    var args=OS.get_cmdline_user_args()
    output=args[0]
    init_scene()
    var total=0
    var grab=0
    var fps=60.
    var demo=args[1]=="test"
    var spool:FileAccess
    if args.size()>2:
        assert(not FileAccess.file_exists(args[2]))
        spool=FileAccess.open(args[2],FileAccess.WRITE)
        assert(spool)
    for index in chapters.size():
        var ch=[0,12,1,2,3,4,5,6,7,13,8,9,10,11][index]
        var count=roundi(fps*chapters[ch][0])
        if demo or int(args[1])==index:
            var frames=[0,int(.22*count),int(.5*count),int(.7*count),count-1] if demo else range(count)
            for k in frames:
                var first=previous!=ch
                pose(ch,float(k)/fps)
                for _j in (5 if first else 1):await RenderingServer.frame_post_draw
                var image=root.get_texture().get_image()
                assert(image.get_size()==Vector2i(1920,1080))
                var dest=output.path_join("%05d.png"%(total+k))
                if spool:
                    image.convert(Image.FORMAT_RGB8)
                    spool.store_buffer(image.get_data())
                else:assert(image.save_png(dest)==OK)
                grab+=1
                if k%120==0:print("SHOT ",ch," ",k)
        total+=count
    if spool:spool.close()
    print("MOVIE ",total," ",grab)
    quit()
