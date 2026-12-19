extends SceneTree
# Contrasting complete states, including low funds, old/new testimony, and all gear descriptions.
var h
var visited=0
var faults=[]
var queue=[]
func _initialize():
    review.call_deferred()

func drawn(label):
    h.targets.clear()
    h.queue_redraw()
    await process_frame
    await process_frame
    visited+=1
    if h.targets.is_empty():
        print("FAIL no drawing at ",label)
        quit(2)
        return
    for f in h.faults:
        if f not in faults:
            faults.append(f)
            print("FAULT ",label," ",f)
    h.faults.clear()

func push(key):
    h.press(key)
    await drawn(key)

func fresh():
    h.trip=preload("res://trip.gd").new()
    h.sheet=""
    h.inn=""
    h.selected=0
    h.pending=""
    h.running=false
    h.mini=false
    h.sync()

func check_room():
    await drawn("open")
    for key in ["hero","bag","map"]:
        await push(key)
        if key=="hero":
            for j in 3:await push("face"+str(j))
        if key=="bag":
            for k in h.trip.counts:
                if h.trip.counts[k]>0 or (k=="ore" and h.trip.ground):await push("item:"+k)
        if key=="map":
            for i in h.trip.notes.size():
                h.note_index=i
                await drawn("note "+str(i))
    h.cancel()
    await drawn("closed")

func review():
    var page=load("res://main.tscn").instantiate()
    root.add_child(page)
    h=page.hud
    h.audit=true
    await drawn("shore")
    await push("bag")
    for j in 3:
        await push("face"+str(j))
        for g in h.OUTFITS[j]: await push("gear:"+str(g))
    for variant in ["block","flash","shade","walk"]:
        fresh()
        var t=h.trip
        if variant!="walk":
            await push("look")
            await push("post" if variant=="shade" else "all")
            await push(variant)
            await push("go")
            if variant=="block":
                await check_room()
                await push("bind")
        else:
            t.seconds=t.CLOSE+1
            t.change_bale()
        await check_room()
        for cmd in ["home","ridge","town:sister","town:exit","town:inn","town:scales","town:details","town:trade","sell","town:details","town:trade","town:sister","town:inn"]: await push(cmd)
        if variant=="block":await push("sister")
        elif variant=="shade":await push("light")
        await check_room()
        await push("sleep")
        await check_room()
        await push("again")
        await push("verify")
        await push("inspect")
        if t.ground:await push("retrieve")
        await push("finish")
        await check_room()
        if t.phase!="complete":faults.append("wrong end "+t.phase)
    print("RESULT layouts=",visited," issues=",faults.size())
    quit(1 if faults.size() else 0)
