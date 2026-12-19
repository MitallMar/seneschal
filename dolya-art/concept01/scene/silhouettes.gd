extends Node2D
# Static colour key printed together with the illustrated costume sheets.
var ink:=Color("d9b677")
var samples:=PackedColorArray([Color("d9b677"),Color("82ada0"),Color("b1a2c6"),Color("ef6551")])
var font:=SystemFont.new()

func _ready():
    font.font_names=PackedStringArray(["Georgia","Palatino Linotype","DejaVu Serif"])
    scale=Vector2.ONE*get_viewport().get_visible_rect().size.x/1920.

func set_plate(sheet:ImageTexture):
    var sprite:=Sprite2D.new()
    sprite.texture=sheet
    sprite.centered=false
    sprite.scale=Vector2(1920.,1080.)/sheet.get_size()
    sprite.show_behind_parent=true
    var m:=ShaderMaterial.new()
    m.shader=preload("res://proof.gdshader")
    m.set_shader_parameter("swatches",samples)
    m.set_shader_parameter("rock",load("res://art/rock_face_03/rock_face_03_diff_1k.jpg"))
    sprite.material=m
    add_child(sprite)
    queue_redraw()

func _draw():
    var titles:=["Страж","Разведчица","Маг","Противник"]
    for i in 4:
        var x:=240.+i*480.
        draw_string(font,Vector2(x-219.,80.),titles[i],HORIZONTAL_ALIGNMENT_CENTER,438.,32,Color("eadbc0"))
        draw_line(Vector2(x-177,575),Vector2(x-19,575),Color("8b744f"),1.1,true)
        draw_line(Vector2(x+19,575),Vector2(x+177,575),Color("8b744f"),1.1,true)
        var v:=Vector2(x,575)
        draw_colored_polygon(PackedVector2Array([v+Vector2(-7,0),v+Vector2(0,-10),v+Vector2(7,0),v+Vector2(0,10)]),samples[i])
