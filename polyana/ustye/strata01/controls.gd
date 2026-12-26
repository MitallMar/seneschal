extends Control
# A slim, click-through field guide. All actions also have keyboard equivalents.
var world
var hits:Array=[]
var hover:=-1
var face:=SystemFont.new()
var serif:=SystemFont.new()
const PARCHMENT:=Color("f7ead1")
const GOLD:=Color("eac37f")
const FADE:=Color("b1c2bd")
const INK:=Color("101c20ec")
const NAMES:=["Две зарубки","Известняк","Песчаник","Базальт"]
const STATES:=["Нетронутая","Снят край","Остался центр","Выработана"]
const TYPES:=["Друза","Медовый шпат","Иглы"]
func _ready():
    face.font_names=["Segoe UI","Arial"]
    serif.font_names=["Georgia","Times New Roman"]
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    resized.connect(queue_redraw)

func slab(rect:Rect2):
    draw_rect(rect,INK)
    draw_rect(rect.grow(-1),Color("8a805d99"),false,1.3)

func lettering(x:float,y:float,s:String,px:int=20,ink:Color=PARCHMENT,f:Font=null):
    draw_string(f if f else face,Vector2(x,y),s,HORIZONTAL_ALIGNMENT_LEFT,-1,px,ink)

func button(x:float,y:float,w:float,title:String,id:int,active:=false):
    var rect:=Rect2(x,y,w,52)
    var hl:=id==hover
    hits.append([rect,id])
    if active or hl:draw_rect(rect.grow(-3),Color("60533a" if active else "334545"))
    if active:draw_rect(Rect2(x+4,y+48,w-8,3),GOLD)
    draw_string(face,Vector2(x,y+34),title,HORIZONTAL_ALIGNMENT_CENTER,w,21,GOLD if active else PARCHMENT)

func _draw():
    if not world:return
    hits.clear()
    var right:=size.x-36.
    var y:=size.y-103.
    slab(Rect2(36,30,416,90))
    draw_line(Vector2(54,48),Vector2(54,101),GOLD,3.)
    lettering(72,62,"СТАРЫЕ ОЗЁРА    /    I ЯРУС     •     ЭТЮД 01",16,GOLD)
    lettering(71,99,"Порода и жила",34,PARCHMENT,serif)
    slab(Rect2(right-796,30,796,54))
    for k in 4:button(right-794.+k*198,31,198,str(k+1)+"   "+NAMES[k],k,world.art_mode==k)
    slab(Rect2(right-796,91,796,54))
    button(right-794,92,275,"Tab   Сравнить",10)
    button(right-519,92,290,"G   Только порода",11,not world.fixture)
    button(right-229,92,227,"H   Скрыть",12)
    var m=world.art_mode
    if m!=0 and world.fixture:
        slab(Rect2(36,139,416,158))
        button(38,140,412,"E    "+STATES[world.mined]+"    ·    "+str([7,3,1,0][world.mined])+" / 7",13)
        button(38,192,412,"C    "+TYPES[world.gem_type]+"    ›",14)
        button(38,244,412,"Пробел    Вспугнуть Осыпника",15)
    var x:=(size.x-1572)*.5
    slab(Rect2(x,y,1572,54))
    for k in 7:button(x+2+224*k,y+1,224,["F1    Берег 16 м","F2    Берег 32 м","F3    Жила","F4    Крепь","F5    Засада","F6    Туда","F7    Обратно"][k],20+k,world.view==k)
    var text:="Колесо   масштаб     ·     ЛКМ   сдвиг     ·     ПКМ   поворот     ·     R   сброс     ·     H   интерфейс     ·     Esc   выход"
    if world.art_mode==0:text="Исходный этюд     ·     Tab   вернуться к пробе     ·     H   интерфейс     ·     Esc   выход"
    draw_string_outline(face,Vector2(x,y+81),text,HORIZONTAL_ALIGNMENT_CENTER,1572,18,4,Color("071113"))
    draw_string(face,Vector2(x,y+81),text,HORIZONTAL_ALIGNMENT_CENTER,1572,18,PARCHMENT)

func hit(pt:Vector2)->int:
    if visible:
        for record in hits:
            if record[0].has_point(pt):return record[1]
    return -1
func point(pt:Vector2):
    var k:=hit(pt)
    if k!=hover:
        hover=k
        queue_redraw()
