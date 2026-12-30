extends "res://show.gd"
# Keep the Godot playback phase and camera unchanged while switching the skin.
const PATHS=["res://Original/Spitter.glb","res://A/Spitter.glb","res://B/Spitter.glb"]
var sets=[]
var buttons=[]
var chosen=1
func setup_actor():
    for path in PATHS:
        var item=load(path).instantiate()
        add_child(item)
        sets.append(item)
        item.visible=false
    puff=preload("res://spores.gd").new()
    add_child(puff)
    puff.setup()
    switch_to(chosen)
    for c in [2,3,4]:
        var samples=[]
        ap.play(CLIPS[c])
        for frame in range(90,106):
            ap.seek(frame/60.,true)
            ap.advance(0)
            samples.append(sk.global_transform*sk.get_bone_global_pose(muzzle))
        outlet[c]=samples
    select(0)
    az=34.;el=49.;span=2.40;target=Vector3(0.,.70,.03)
    camera_place()
func switch_to(i:int):
    chosen=i
    for j in sets.size():sets[j].visible=i==j
    sp=sets[i]
    ap=sp.find_children("*","AnimationPlayer",true,false)[0]
    sk=sp.find_children("*","Skeleton3D",true,false)[0]
    muzzle=sk.find_bone("Muzzle")
    ap.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    ap.play(CLIPS[clip])
    pose()
    sync()
func overhead():
    large=-1;az=0.;el=89.8;span=2.22
    target=Vector3(0.,.61,.045)
    camera_place()
    sync()
func tools():
    super.tools()
    var bar=ui.get_child(0).get_child(0)
    bar.get_child(0).text="Плевун"
    bar.get_child(1).text="Камера"
    for i in 3:
        var b=button(bar,["Q   Первая","W   Известняк","E   Охра"][i],switch_to.bind(i),true)
        bar.move_child(b,i+1)
        buttons.append(b)
    var topview=button(bar,"T   Сверху",overhead)
    bar.move_child(topview,4)
func sync():
    super.sync()
    for i in buttons.size():buttons[i].set_pressed_no_signal(i==chosen)
    if ui:
        status.text="Q W E — облик    ·    T — сверху    ·    H — меню"
func _unhandled_input(event):
    if event is InputEventKey and event.pressed:
        match event.keycode:
            KEY_Q:switch_to(0)
            KEY_W:switch_to(1)
            KEY_E:switch_to(2)
            KEY_T:overhead()
    super._unhandled_input(event)
