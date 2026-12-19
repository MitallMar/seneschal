extends SceneTree
# PNG review of final Control content, against the same 3D shore used by the build.
var h
var page
var path=""
var checks=0
var bad=[]
func _initialize():
    review.call_deferred()

func pump(n=3):
    for i in n:await process_frame
    await RenderingServer.frame_post_draw

func require(condition,note):
    checks+=1
    if not condition:bad.append(note)

func shot(file):
    await pump()
    var image=root.get_texture().get_image()
    var ok=image.save_png(path.path_join(file+".png"))
    require(ok==OK,file+": image")
    print("FRAME ",file," ",image.get_size()," ",h.trip.phase," ",h.sheet," ",h.faults)
    for s in h.faults:
        if s not in bad:bad.append(s)
    h.faults.clear()

func click(id):
    var at=Vector2(-1,-1)
    for b in h.targets:
        if b.id==id and b.enabled:at=b.area.get_center()
    require(at.x>=0,"Cannot click "+id+" in "+h.trip.phase+"/"+h.sheet)
    if at.x<0:
        print("FAIL ",bad)
        quit(1)
        return
    var m=InputEventMouseMotion.new()
    m.position=h.get_viewport_transform()*at
    Input.parse_input_event(m)
    await pump(2)
    require(h.hot==id,"Hover "+id+" got "+h.hot)
    for down in [true,false]:
        var e=InputEventMouseButton.new()
        e.position=m.position
        e.button_index=MOUSE_BUTTON_LEFT
        e.pressed=down
        Input.parse_input_event(e)
        await process_frame
    await pump(2)

func key(k):
    for down in [true,false]:
        var e=InputEventKey.new()
        e.keycode=k
        e.physical_keycode=k
        e.pressed=down
        Input.parse_input_event(e)
        await process_frame
    await pump(2)

func review():
    var args=OS.get_cmdline_user_args()
    path=args[0]
    page=load("res://main.tscn").instantiate()
    root.add_child(page)
    h=page.hud
    h.audit=true
    h.queue_redraw()
    await pump(9)
    print("PROOF engine ",Engine.get_version_info().string," visible=",root.get_visible_rect()," transform=",h.get_viewport_transform()," shards=",page.bank.shards.size())
    require(page.bank.shards.size()==13,"shards")
    if "quick" in args:
        await click("vein")
        await click("post")
        await shot("03-warning")
        print("AUDIT ",checks," fails ",bad)
        quit(0 if bad.is_empty() else 1)
        return
    await shot("01-shore")
    await click("compass")
    await shot("25-minimap")
    await click("tiny")
    await shot("06-map")
    await click("bag")
    await shot("07-pack")
    await click("item:rope")
    await shot("08-rope")
    await key(KEY_C)
    await shot("09-hero")
    await click("face1")
    await shot("10-tala")
    await click("face2")
    await shot("11-veya")
    await click("wear")
    await shot("26-gear")
    await click("scope:2")
    await shot("27-archer")
    await click("scope:1")
    await shot("28-shield")
    await click("scope:0")
    await key(KEY_ESCAPE)
    await click("compass")
    await click("vein")
    await shot("02-finds")
    await click("post")
    await shot("03-warning")
    h.draw_faces=false
    h.queue_redraw()
    var extra=load("res://tests/density.gd").new()
    extra.h=h
    h.add_child(extra)
    await shot("38-six")
    extra.count=10
    extra.queue_redraw()
    await shot("39-ten")
    extra.queue_free()
    h.draw_faces=true
    h.queue_redraw()
    await pump()
    await click("shade")
    await shot("04-order")
    await key(KEY_SPACE)
    await key(KEY_I)
    await shot("12-finds-pack")
    await key(KEY_ESCAPE)
    await click("home")
    await shot("05-return")
    await click("boat")
    await shot("13-ustye")
    await click("town:details")
    await shot("14-profit")
    await click("town:trade")
    await click("sell")
    await shot("15-sale")
    await click("back")
    await shot("16-town")
    await click("town:sister")
    await shot("17-home")
    await click("town:inn")
    await shot("18-evening")
    await click("light")
    await shot("19-light")
    await click("sleep")
    await shot("20-message")
    await click("alt_map")
    await shot("21-map-both")
    await click("toggle")
    await shot("22-map-single")
    await key(KEY_ESCAPE)
    await click("again")
    await shot("23-evidence")
    await click("verify")
    await click("inspect")
    await click("finish")
    await shot("24-done")
    require(h.trip.phase=="complete" and h.trip.gesture=="light","finish")
    require(h.trip.purse==16,"personal money")
    # Entire conventional path without opening any top-level page.
    await key(KEY_R)
    await click("yes")
    require(h.trip.phase=="bank","new trip")
    var routine=0
    for cmd in ["look","post","shade","go","home","boat","sell","town:bed","light","sleep","again","verify","inspect","finish"]:
        await click(cmd)
        require(h.sheet=="","unexpected overlay after "+cmd)
        routine+=1
    require(h.trip.phase=="complete","finish without sheets")
    print("FREE path decisions ",routine)
    await key(KEY_R)
    await click("yes")
    for cmd in ["look","all","block","clear","flash"]:
        await click(cmd)
    await key(KEY_SPACE)
    require(h.trip.spent==1 and h.trip.counts.wick==2 and not h.trip.injured,"edit paused order")
    await click("home")
    await click("ridge")
    await shot("29-two")
    await click("sell")
    await click("town:bed")
    await shot("30-no-lamp")
    await click("sleep")
    await click("alt_map")
    await shot("31-no-news")
    await key(KEY_ESCAPE)
    await click("again")
    require(h.trip.slow_detour and not h.trip.heard,"detour when no report")
    await click("verify")
    await key(KEY_M)
    await shot("32-confirmed")
    await key(KEY_ESCAPE)
    await key(KEY_R)
    await click("yes")
    await click("look")
    await click("all")
    await click("block")
    await key(KEY_SPACE)
    await shot("33-wound")
    await click("alt_bag")
    await shot("34-overload")
    await key(KEY_ESCAPE)
    await click("bind")
    require(h.trip.ground and h.trip.dressed and not h.trip.counts.ore,"put bale at sign")
    await shot("35-left")
    await click("home")
    await click("ridge")
    await click("sell")
    await click("town:sister")
    await click("sister")
    await click("sleep")
    await click("again")
    await click("inspect")
    await shot("36-cargo")
    await click("retrieve")
    require(h.trip.counts.ore==1 and h.trip.reclaimed,"retrieved exactly the old parcel")
    await click("verify")
    await click("finish")
    await key(KEY_R)
    await click("yes")
    await click("bag")
    await click("bale")
    await key(KEY_ESCAPE)
    await click("home")
    await click("boat")
    await click("town:details")
    await shot("37-empty")
    await click("town:trade")
    await click("sell")
    await click("town:bed")
    await click("sleep")
    require(h.trip.reserve==48 and h.trip.purse==16,"loss absorbed by pot")
    print("AUDIT ",checks," fails ",bad)
    quit(1 if bad.size() else 0)
