extends Node
## Invoked only with the explicit --check-interface build switch. Never touches player saves.
var view
var faults=[]
var clicks=0
var pages=[]
func run(h):
    view=h
    view.audit=true
    for i in 12:await get_tree().process_frame
    var names=["map","bag","hero"]
    for i in names:
        await click(i)
        if h.sheet!=i:faults.append("page "+i)
        else:pages.append(i)
    await click("habit")
    if h.trip.post_default:faults.append("standing order")
    await click("wear")
    await click("scope:2")
    await click("gear:4")
    if h.gear_owner!=1 or h.garment_id!=4:faults.append("gear")
    await click("scope:all")
    await click("item:rope")
    await click("close")
    for step in ["vein","post","shade","clear","shade","go","home","boat","town:details","town:trade","sell","town:bed","light","sleep","alt_map","toggle","close","again","verify","inspect","finish"]:
        await click(step)
    if view.trip.phase!="complete" or view.trip.purse!=16 or view.trip.slow_detour or not view.trip.heard:
        faults.append("result")
    if not view.world.pilings.visible or view.world.landing.visible:faults.append("wharf")
    if view.faults.size():faults.append_array(view.faults)
    print("PROOF final=",h.trip.phase," clicks=",clicks," pages=",pages," cashQ=",view.trip.purse," errors=",faults)
    get_tree().quit(0 if faults.is_empty() else 1)

func click(key):
    var root=get_tree().root
    var centre=Vector2(-1,-1)
    for t in view.targets:
        if t.id==key and t.enabled:centre=t.area.get_center()
    if centre.x<0:
        print("FAIL ",key," in ",view.trip.phase," targets ",view.targets)
        get_tree().quit(1)
        return
    var where=view.get_viewport_transform()*centre
    for state in [true,false]:
        var e=InputEventMouseButton.new()
        e.position=where
        e.button_index=MOUSE_BUTTON_LEFT
        e.pressed=state
        Input.parse_input_event(e)
        await get_tree().process_frame
    for i in 4:await get_tree().process_frame
    clicks+=1
    if root.get_visible_rect().size.x<1:faults.append("viewport")
