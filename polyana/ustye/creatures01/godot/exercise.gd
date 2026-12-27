extends "res://stage.gd"
# Exercise the review scene in a fresh process. Never send input to the user's other windows.
func send(k):
    var ev=InputEventKey.new()
    ev.keycode=k
    ev.pressed=true
    root.window_input.emit(ev)

func go():
    super.go()
    await process_frame
    assert(manual and models.size()>=1 and root.window_input.is_connected(key_event))
    if models.size()!=3:
        send(KEY_RIGHT)
        send(KEY_SPACE)
        send(KEY_PERIOD)
        await process_frame
        assert(move==1 and held_frame and running_time>0.)
        for i in models.size():
            send(KEY_1+i)
            send(KEY_TAB)
            await process_frame
            assert(chosen==i and models.values()[i].pivot.visible)
        print("CREATURE_UI_OK")
        quit()
        return
    send(KEY_2)
    assert(chosen==1)
    send(KEY_RIGHT)
    send(KEY_SPACE)
    send(KEY_PERIOD)
    await process_frame
    assert(held_frame and move==1 and abs(running_time-1./60.)<.00001)
    send(KEY_V)
    await process_frame
    assert(chosen==1 and gauge_test and disc.visible)
    running_time=1.28
    await process_frame
    assert(disc.position.y>1.0 and models.scoop.active=="Lift")
    send(KEY_TAB)
    send(KEY_3)
    await process_frame
    assert(chosen==2 and view==1 and not disc.visible)
    for k in models:
        for clip in models[k].data.clips:
            for angle in views:
                show_frame({"id":k,"clip":clip,"time":.1,"view":angle})
                assert(models[k].pivot.visible)
    send(KEY_R)
    assert(running_time==0.)
    print("CREATURE_UI_OK")
    quit()
