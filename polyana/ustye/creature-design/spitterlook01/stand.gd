extends "res://show.gd"
# Keep the time, projection and lighting fixed on selection.
var sets=[]
var buttons=[]
var chosen=3
var live=preload("res://tension.gd").new()
var warm=true
var sun=[]
var toggle_light:Button

func setup_actor():
    effect=false
    for node in get_children():
        if node is DirectionalLight3D:sun.append([node,node.transform,node.light_energy,node.light_color])
    for key in ["O","A","B","B"]:
        var animal=load("res://%s/Spitter.glb"%key).instantiate()
        add_child(animal)
        sets.append(animal)
        animal.visible=false
        for mesh in animal.find_children("*","MeshInstance3D",true,false):
            mesh.mesh.surface_get_material(0).texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
    live.attach(sets[3],load("res://Wrinkle.png"))
    puff=preload("res://spores.gd").new()
    add_child(puff)
    puff.setup()
    switch_to(chosen)
    for c in [2,3,4]:
        var samples=[]
        ap.play(CLIPS[c])
        for tick in range(90,106):
            ap.seek(tick/60.,true)
            ap.advance(0)
            samples.append(sk.global_transform*sk.get_bone_global_pose(muzzle))
        outlet[c]=samples
    select(2)
    closeup()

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

func pose():
    super.pose()
    if chosen==3:live.update()

func relight():
    warm=not warm
    var lamps=[[Vector3(3.2,3.8,1.35),1.27,"#f8f6ea"],[Vector3(-1.6,1.05,-2.05),1.15,"#aed2ed"],[Vector3(-2.2,-.37,1.7),.19,"#ffd5ba"]]
    for i in sun.size():
        var l=sun[i][0]
        if warm:
            l.transform=sun[i][1]
            l.light_energy=sun[i][2]
            l.light_color=sun[i][3]
        else:
            l.position=lamps[i][0]
            l.look_at(Vector3.ZERO,Vector3.UP)
            l.light_energy=lamps[i][1]
            l.light_color=Color(lamps[i][2])
    cam.environment.ambient_light_energy=.42 if warm else .31
    cam.environment.ambient_light_color=Color("#bccee0" if warm else "#ccd9e6")
    sync()

func detail(i:int):
    large=-1
    az=[16.,38.,0.][i]
    el=[10.,13.,89.8][i]
    span=[1.11,1.08,1.93][i]
    target=[Vector3(0.,1.142,.49),Vector3(.34,.698,-.016),Vector3(0.,.61,.045)][i]
    camera_place()
    sync()

func tools():
    super.tools()
    var bar=ui.get_child(0).get_child(0)
    bar.get_child(0).text="Плевун"
    bar.get_child(1).text="Размер"
    for i in 4:
        var b=button(bar,["Q  Исходник","W  А","E  Б","Y  Б+"][i],switch_to.bind(i),true)
        bar.move_child(b,i+1)
        buttons.append(b)
    for i in 3:
        var b=button(bar,["Пасть","Мешок","Сверху"][i],detail.bind(i))
        bar.move_child(b,i+5)
    toggle_light=button(bar,"Свет",relight,true)
    bar.move_child(toggle_light,8)

func sync():
    super.sync()
    if not ui or not toggle_light:return
    toggle_light.set_pressed_no_signal(not warm)
    for i in buttons.size():buttons[i].set_pressed_no_signal(i==chosen)
    status.text="U  Пасть    I  Мешок    L  Свет    H  Меню"

func _unhandled_input(event):
    if event is InputEventKey and event.pressed and not event.echo:
        match event.keycode:
            KEY_Q:switch_to(0)
            KEY_W:switch_to(1)
            KEY_E:switch_to(2)
            KEY_Y:switch_to(3)
            KEY_U:detail(0)
            KEY_I:detail(1)
            KEY_T:detail(2)
            KEY_L:relight()
    super._unhandled_input(event)
