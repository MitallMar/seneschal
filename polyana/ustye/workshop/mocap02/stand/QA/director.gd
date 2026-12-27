extends SceneTree
# Lossless captures of actual playback, plus an edit list for 60 fps delivery.
var lab
var overlay
var folder
var title=""
var detail=""
var order=[]
var proof={}
var chapter=0
var series=""
var variant=""

func _initialize():
    call_deferred("test")

func draw():
    overlay.draw_rect(Rect2(0,0,1920,186),lab.BG)
    overlay.draw_rect(Rect2(0,947,1920,133),lab.BG)
    lab.label_text(overlay,Vector2(29,51),"ГОНЧАЯ     /     MOCAP 02",24,lab.MINT,lab.bold)
    lab.label_text(overlay,Vector2(28,114),title,47,lab.TXT,lab.bold)
    lab.label_text(overlay,Vector2(29,158),detail,25,lab.HINT)
    lab.label_text(overlay,Vector2(1520,52),"0%d     /     05"%chapter,24,lab.HINT,lab.mono)
    lab.label_text(overlay,Vector2(1520,108),lab.Menu.MODES[lab.mode],26,lab.TXT,lab.bold)
    lab.label_text(overlay,Vector2(1520,151),lab.Menu.METHODS[lab.method],23,lab.MINT)
    var foot="Правая передняя лапа      /      "+("Замедление вдвое" if chapter==5 else "Замедление в четыре раза")
    if lab.inputs:foot="Цветные области на сетке      /      Регистрация по двум синхронным видам"
    lab.label_text(overlay,Vector2(28,1005),foot,24,lab.TXT,lab.bold)
    lab.label_text(overlay,Vector2(29,1045),"Синтетические снимки  ·  60 кадров/с  ·  Между ключами показана интерполяция Godot",21,lab.HINT)
    lab.label_text(overlay,Vector2(1609,1020),"Доля искателя",27,lab.TXT,lab.bold)

func take(ch:int,head:String,line:String,layout:int,version:String,clip:String,cam:int,frames:Array):
    title=head
    detail=line
    chapter=ch
    lab.ver=version
    lab.mode=series
    lab.method=variant
    lab.clip=clip
    lab.frame=0
    lab.playing=false
    lab.inputs=ch==2
    lab.layout=layout
    lab.bones=ch!=5
    lab.set_camera(cam)
    lab.refresh()
    overlay.queue_redraw()
    for i in 5:await process_frame
    var names=[]
    for f in frames:
        lab.go(f)
        await process_frame
        await RenderingServer.frame_post_draw
        var name="%d-%03d.png"%[ch,names.size()]
        var result=root.get_texture().get_image().save_png(folder+"/"+name)
        assert(result==OK)
        var a=[]
        for j in 2:
            var x=lab.fields[j].heads
            var bend=rad_to_deg((x[18]-x[17]).angle_to(x[19]-x[18]))
            assert(abs(bend-lab.charts[j].angle[roundi(f*4)][1])<.01)
            a.append(bend)
        proof[name]={"frame":f,"angle":a,"version":lab.versions,"method":lab.methods,"chapter":ch}
        names.append(name)
    return names

func hold(name:String,n:int):
    for i in n:order.append(name)

func test():
    var args=OS.get_cmdline_user_args()
    folder=args[0]
    series=args[1]
    variant=args[2]
    lab=load("res://lab.tscn").instantiate()
    root.add_child(lab)
    overlay=Control.new()
    root.add_child(overlay)
    overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    overlay.mouse_filter=Control.MOUSE_FILTER_IGNORE
    overlay.draw.connect(draw)
    var run=range(136).map(func(i):return i*.25)
    var pair=await take(1,"Два выноса правой лапы","Один распознаватель, одинаковые камеры. Слева восстановление v10, справа v11.",1,"v10","run",0,run)
    hold(pair[83],92)
    for k in 136:
        var j=(k+83)%136
        order.append(pair[j])
        if j==12 or j==36:hold(pair[j],58)
    order.append_array(pair.slice(83))
    order.append_array(pair.slice(0,83))
    var photos=await take(2,"По каким снимкам восстановлен бег","Версия v11. Третий вид показан для контроля. Кружки обозначают слабые оценки сети.",0,"v11","run",0,range(34))
    for j in 34:hold(photos[j],5 if j!=3 else 61)
    var old=await take(3,"Сохранился ли излом в прежнем беге?","Слева движение из исходной модели. Справа результат по пикселям той же версии.",0,"v10","run",0,run)
    order.append_array(old)
    hold(old[83],69)
    order.append_array(old.slice(83))
    order.append_array(old.slice(0,83))
    var fixed=await take(4,"Как передался исправленный вынос?","То же сравнение на v11. График внизу показывает сгиб правого запястья.",0,"v11","run",0,run)
    order.append_array(fixed)
    order.append_array(fixed.slice(0,13))
    hold(fixed[12],75)
    order.append_array(fixed.slice(13))
    var orbit=await take(5,"Когда лапы скрываются при обороте","Камеры не вращаются вместе с Гончей. Ориентация тела восстановлена из снимков.",0,"v11","leapLeft360",1,range(125).map(func(i):return i*.5))
    order.append_array(orbit)
    order.append_array(orbit)
    hold(orbit.back(),52)
    var file=FileAccess.open(folder+"/edit.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"order":order,"proof":proof,"mode":series,"method":variant}))
    file.close()
    print("RESULT PASS unique=",proof.size()," frames=",order.size())
    lab.free()
    overlay.free()
    quit()
