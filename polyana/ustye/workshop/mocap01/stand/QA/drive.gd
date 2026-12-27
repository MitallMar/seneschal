extends SceneTree
# Viewport-only input. Never clicks the OS or injects into a user's running instance.
var lab
var folder
var errors=[]
var checks=0
var images=0

func _initialize():
    call_deferred("test")

func verify(ok:bool,what:String):
    checks+=1
    if not ok:
        errors.append(what)
        print("FAIL ",what)

func wait_screen(count=3):
    for i in count:await process_frame
    await RenderingServer.frame_post_draw

func capture(tag:String):
    await wait_screen(5)
    var shot=root.get_texture().get_image()
    verify(shot.save_png(folder+"/"+tag+".png")==OK,"Save "+tag)
    images+=1

func key(code,shift=false):
    for down in [true,false]:
        var event=InputEventKey.new()
        event.keycode=code
        event.physical_keycode=code
        event.shift_pressed=shift
        event.pressed=down
        Input.parse_input_event(event)
        await process_frame
    await process_frame

func mouse(at:Vector2,button=MOUSE_BUTTON_LEFT,press=true):
    var event=InputEventMouseButton.new()
    event.button_index=button
    event.pressed=press
    event.position=at
    event.global_position=at
    event.button_mask=(1<<(button-1)) if press else 0
    root.push_input(event,true)
    await process_frame

func motion(at:Vector2,delta:Vector2,button=0):
    var event=InputEventMouseMotion.new()
    event.position=at
    event.global_position=at
    event.relative=delta
    event.button_mask=(1<<(button-1)) if button else 0
    root.push_input(event,true)
    await process_frame

func click(at:Vector2):
    await motion(at,Vector2.ZERO)
    await mouse(at)
    await mouse(at,MOUSE_BUTTON_LEFT,false)
    await process_frame

func press(id:String):
    await click(lab.buttons[id].get_global_rect().get_center())

func choose(id:String,i:int):
    var node=lab.buttons[id]
    node.select(i)
    node.item_selected.emit(i)
    await process_frame

func test():
    folder=OS.get_cmdline_user_args()[0]
    lab=load("res://lab.tscn").instantiate()
    root.add_child(lab)
    await wait_screen(9)
    verify(lab.loaded and lab.tick==88 and lab.clip=="run","Start pose")
    await capture("start")
    await press("next")
    verify(lab.tick==92 and not lab.playing,"Next")
    await press("prev")
    verify(lab.tick==88,"Previous")
    await key(KEY_LEFT,true)
    verify(lab.tick==87,"Quarter frame")
    await key(KEY_HOME)
    verify(lab.tick==0,"Home")
    await key(KEY_END)
    verify(lab.tick==lab.stop,"End")
    await press("focus")
    verify(lab.tick==88,"Focus")
    await press("play")
    verify(lab.playing,"Play")
    var fps=[]
    var first=lab.tick
    for i in 45:
        await process_frame
        fps.append(lab.get_process_delta_time())
    verify(lab.tick!=first,"Animated")
    await key(KEY_SPACE)
    verify(not lab.playing,"Space")
    await click(Vector2(960,881))
    verify(lab.tick==68,"Click graph")
    await mouse(Vector2(960,881))
    await motion(Vector2(1406,900),Vector2(446,19),1)
    await mouse(Vector2(1406,900),1,false)
    verify(lab.tick==102,"Scrub")
    var initial=lab.az
    await mouse(Vector2(860,410))
    await motion(Vector2(930,418),Vector2(70,8),1)
    await mouse(Vector2(930,418),1,false)
    verify(abs(lab.az-initial)>.1,"Orbit")
    await mouse(Vector2(860,410),2)
    await motion(Vector2(900,429),Vector2(40,19),2)
    await mouse(Vector2(900,429),2,false)
    verify(lab.offset.length()>.05,"Pan")
    await mouse(Vector2(880,418),MOUSE_BUTTON_WHEEL_UP)
    await mouse(Vector2(880,418),MOUSE_BUTTON_WHEEL_UP,false)
    verify(lab.zoom<1.,"Zoom")
    await press("reset")
    await press("focus")
    verify(lab.offset==Vector3.ZERO and lab.zoom==1. and lab.tick==88,"Restore")
    for item in ["bones","ghost","errors"]:
        await press(item)
    verify(lab.layer_bones and lab.layer_ref and lab.layer_err,"Overlay switches")
    await capture("layers")
    var mid=lab.actors[1]
    var point=mid.projected(mid.heads)[mid.bind_index["CarpusR"]]
    await motion(point,Vector2.ONE)
    await capture("probe")
    await press("review")
    verify(lab.review_on and lab.first_added(1)>=0 and lab.first_added(2)<0,"Compare flags")
    await capture("review")
    var target=lab.first_added(1)
    await click(lab.review.get_child(0).get_global_rect().get_center())
    verify(not lab.review_on and lab.tick==target,"Jump to new issue")
    await press("reset")
    await key(KEY_TAB)
    verify(lab.mode=="side_top","Case")
    await key(KEY_TAB,true)
    verify(lab.mode=="clean","Prev case")
    await key(KEY_DOWN)
    verify(lab.clip=="trot" and lab.tick==104,"Switch to trot")
    await key(KEY_UP)
    verify(lab.clip=="run","Back to run")
    await key(KEY_5)
    verify(lab.view==5,"Paw")
    await press("solo1")
    verify(lab.maximized==1 and lab.actors[1].size==Vector2(1920,1080),"Expand")
    await capture("expanded")
    await press("solo1")
    verify(lab.maximized==-1,"Collapse")
    await key(KEY_R)
    await press("help")
    verify(lab.help_on,"Open help")
    await key(KEY_ESCAPE)
    verify(not lab.help_on,"Close help")
    await choose("clip",1)
    await choose("case",4)
    await choose("metric",4)
    await choose("method",4)
    verify(lab.ours=="plate" and lab.clip=="strike" and lab.mode=="noise3" and lab.metric==4,"Noise and contact")
    await press("peak2")
    verify(lab.tick==lab.series.plate.peaks[4],"Peak")
    await capture("contact")
    await key(KEY_M)
    verify(lab.ours=="kin","Cycle calculation")
    await choose("case",7)
    await press("review")
    await capture("missing")
    await key(KEY_D)
    verify(not lab.review_on,"Close review")
    await choose("clip",9)
    verify(lab.mode=="clean" and lab.buttons["case"].is_item_disabled(1),"Only supported tests")
    await choose("clip",4)
    await choose("case",12)
    await choose("metric",3)
    await press("peak1")
    verify(lab.tick==lab.series.stock.peaks[3],"Stock peak")
    await capture("twist")
    for idx in lab.variants.size():
        await choose("case",idx)
        verify(lab.actors[2].hound.mode==lab.variants[idx],"Variant %s"%idx)
    for idx in 7:
        await choose("metric",idx)
        verify(lab.metric==idx,"Metric %s"%idx)
    await choose("speed",3)
    await choose("case",0)
    await choose("metric",0)
    await choose("clip",1)
    lab.go(68)
    await capture("bite")
    await press("solo2")
    for i in [6,7]:
        await choose("view",i)
        for heading in 4:
            lab.az=heading*PI/2.
            lab.update_pose()
            for light in 2:
                if int(lab.warm)!=light:await key(KEY_L)
                await capture("field-%s-%s-%s"%[i,heading,light])
    await key(KEY_ESCAPE)
    verify(lab.maximized==-1,"Return from field")
    await key(KEY_L)
    for k in lab.SCENES.size():
        await key(KEY_F2+k)
        var a=lab.SCENES[k]
        verify(lab.clip==a[1] and lab.mode==a[2] and lab.ours==a[3] and lab.tick==roundi(a[5]*4),"Preset %s"%k)
        if k in [1,2,3,4,7]:await capture("preset-"+str(k))
    await choose("presets",1)
    verify(lab.mode=="clean" and lab.tick==88 and lab.layer_err,"Back to baseline")
    await press("reset")
    for k in lab.actions.size():
        await choose("clip",k)
        verify(lab.actors[2].hound.clip==lab.actions[k] and lab.mode=="clean","Clip %s"%k)
    var summary=FileAccess.open(folder+"/ui.json",FileAccess.WRITE)
    summary.store_string(JSON.stringify({"checks":checks,"errors":errors,"captures":images,"delta":fps}))
    summary.close()
    lab.free()
    if errors:
        print(errors)
        quit(1)
    else:
        print("RESULT PASS checks=",checks," images=",images)
        quit()
