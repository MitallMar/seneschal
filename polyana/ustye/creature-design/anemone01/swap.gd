extends "res://show.gd"
# Keep the time of both resting phrases on the same 18 s clock.
var current=false
var before:Button
var after:Button

func sequence():
    if not current:
        if clip==0:return "Anemone"
        if clip==1:return "Attend"
    return CLIPS[clip]

func duration()->float:
    return 1080. if clip==0 else super.duration()

func set_style(old:bool):
    current=old
    if clip<2:
        ap.play(sequence())
        pose()
    sync()

func select(i:int):
    clip=i
    f=0.
    ap.play(sequence())
    pose()
    sync()

func pose():
    var t=fmod(f,270.) if clip==0 and current else f
    if not ap.is_playing() or ap.assigned_animation!=sequence():ap.play(sequence())
    ap.seek(t/60.,true)
    ap.advance(0)
    if effect and outlet.has(clip):
        puff.display((f-90.)/60.,outlet[clip])
    else:puff.visible=false

func tools():
    super.tools()
    var bar=ui.get_child(0).get_child(0)
    bar.get_child(0).text="Плевун"
    bar.get_child(1).text="Размер"
    before=button(bar,"Q   Сейчас",set_style.bind(true),true)
    after=button(bar,"E   Актиния",set_style.bind(false),true)
    bar.move_child(before,1)
    bar.move_child(after,2)
    readout.custom_minimum_size.x=252.
    sync()

func sync():
    super.sync()
    if not ui or not after:return
    before.set_pressed_no_signal(current)
    after.set_pressed_no_signal(not current)
    if clip<2:
        readout.text="%s   ·   %05.2f / %d с" % [NAMES[clip],f/60.,duration()/60.]
        status.text="Q / E   Сравнить    ·    U   Пасть    ·    H   Меню"
    else:
        status.text="Одинаковое действие у обеих версий"

func _unhandled_input(event):
    if event is InputEventKey and event.pressed and not event.echo:
        if event.keycode==KEY_Q:set_style(true)
        if event.keycode==KEY_E:set_style(false)
    super._unhandled_input(event)
