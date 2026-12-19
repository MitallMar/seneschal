extends SceneTree
## Actor contact, visibility and effects. No save files or real input.
## Optional -- --shots-dir=<absolute directory> requires a rendering window.
const STEP=1./60.
var shots=""
var failures=0
var checks=0
var cache={}

func _initialize():
    for s in OS.get_cmdline_user_args():
        if s.begins_with("--shots-dir="):shots=s.trim_prefix("--shots-dir=")
    if not shots.is_empty():
        DirAccess.make_dir_recursive_absolute(shots)
    call_deferred("_run")

func check(ok,title):
    checks+=1
    if not ok:
        print("ACTORS_FAIL ",title)
        failures+=1

func snap(key):
    if shots.is_empty() or DisplayServer.get_name()=="headless":return
    for i in 4:await process_frame
    await RenderingServer.frame_post_draw
    check(root.get_texture().get_image().save_png(shots.path_join(key+".png"))==OK,key)

func bottom(m):
    if not cache.has(m):cache[m]=m.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
    var t=m.global_transform
    var best=INF
    for p in cache[m]:best=minf(best,(t*p).y)
    return best

func fixture():
    # Test the assembled GLBs on a flat patch. No offsets for height changes.
    var scene=Node3D.new()
    root.add_child(scene)
    var g=preload("res://ground.gd").new()
    check(g.load_map(),"fixture map")
    g.high.fill(96)
    g.links.fill(1)
    g.tile.fill(1)
    var party=preload("res://actors.gd").new()
    scene.add_child(party)
    party.setup(g)
    var units=[]
    var base=Vector2(50,50)
    for i in 9:
        units.append({"id":i,"pos":base+Vector2.RIGHT*1.52*(i-2.5),"face":Vector2.DOWN,
            "hp":90.,"moving":true,"attack":.0,"hit":.0,"wind":.0,"kind":["hound","listener","brute"][i%3]})
    var lo=[INF,INF,INF]
    var hi=[-INF,-INF,-INF]
    var landings=[0,0,0,0,0,0]
    for tick in 250:
        var speed=1.6 if tick<125 else 4.5
        for u in units:u.pos+=u.face*speed*STEP
        party.update_view(units,0,[],[],STEP)
        for u in units:
            var b=party.figures[u.id].part
            var animal=int(u.id>=6)
            var y=minf(bottom(b.HandL),bottom(b.HandR)) if animal else minf(bottom(b.FootL),bottom(b.FootR))
            if animal:y=minf(y,minf(bottom(b.ShinL),bottom(b.ShinR)))
            var sample=2 if animal else int(tick>=125)
            lo[sample]=minf(lo[sample],y)
            hi[sample]=maxf(hi[sample],y)
            if sample==1 and y<.005:landings[u.id]+=1
    print("ACTORS contact metres [walk,run,beast] min ",lo," max ",hi," run contact ",landings)
    check(lo[0]>-.005 and hi[0]<.006,"one supporting boot during walk")
    check(lo[1]>-.005 and hi[1]<.122 and landings.min()>50 and landings.max()<95,"running support and flight")
    check(lo[2]>-.01 and hi[2]<.058,"four paws including suspension")
    check(party.figures.size()==9,"all models")
    for u in units:
        u.moving=false
        u.pos=base+Vector2.RIGHT*1.52*(u.id-2.5)
    units[6].wind=.41
    units[6].wind_to=units[0].pos
    units[5].working=true
    units[3].packed=false
    units[1].packed=false
    units[8].rage=true
    var shot={"id":3,"type":"arrow","pos":units[3].pos,"to":units[8].pos,"delay":.12,"duration":.34}
    party.update_view(units,2,[],[shot],.095)
    check(party.figures[6].warning.visible and party.figures[5].part.Pick.visible,"attack and pick")
    check(not party.figures[3].part.Pack.visible and party.figures[8].condition.z>0.,"equipment and fury")
    check(party.figures[0].part.Sheath.visible and not party.figures[0].part.GearR.visible,"sheathed")
    check(not party.figures[1].part.Sheath.visible and party.figures[1].part.GearR.visible,"drawn")
    check(party.effects.size()==1 and not party.effects[0].node.visible,"delay")
    party.update_view(units,2,[],[],.065)
    check(party.effects[0].node.visible,"second shaft")
    var frozen=party.effects[0].node.transform
    var pose=party.figures[2].part.HandL.global_transform
    party.update_view(units,3,[],[],.0)
    check(frozen==party.effects[0].node.transform and pose==party.figures[2].part.HandL.global_transform,"pause")
    units[7].hp=.0
    units[7].hit=1.
    units.append({"id":-1,"costume":2,"pos":base+Vector2(6,-2),"face":Vector2.UP})
    for i in 50:party.update_view(units,3,[],[],STEP)
    check(party.effects.is_empty() and party.figures[7].condition==Vector4(0.,1.,0.,0.),"kill flash expires")
    check(party.figures[-1].key=="olesh","visitor")
    if not shots.is_empty():
        units.resize(6)
        units[5].working=false
        units.append({"id":8,"pos":base+Vector2(5.83,0.),"face":Vector2.LEFT,"kind":"brute"})
        await cover(scene,g,units,party,base)
    party.update_view([],-1,[],[],STEP)
    check(party.figures.is_empty(),"clear")
    cache.clear()
    scene.queue_free()
    await process_frame

func cover(scene,g,units,party,base):
    var cam=Camera3D.new()
    scene.add_child(cam)
    cam.projection=Camera3D.PROJECTION_ORTHOGONAL
    cam.size=8.5
    cam.position=g.point(base)+Vector3(0,40.,30.)
    cam.look_at(g.point(base,.88))
    cam.current=true
    var sun=DirectionalLight3D.new()
    scene.add_child(sun)
    sun.look_at(Vector3(-.4,-1.,-.7))
    var wall=MeshInstance3D.new()
    var box=BoxMesh.new()
    box.size=Vector3(12.,6.5,.4)
    wall.mesh=box
    var mat=StandardMaterial3D.new()
    mat.albedo_color=Color("22282a")
    wall.material_override=mat
    scene.add_child(wall)
    wall.position=g.point(base+Vector2(1.,1.81),3.25)
    for u in units:g.tile[g.index(u.pos+Vector2(0,2.7))]=g.ROCK
    party.update_view(units,0,[],[],STEP)
    check(party.figures[0].covered,"near wall")
    await snap("actors-covered")
    wall.visible=false
    await snap("actors-open")
    g.tile.fill(1)
    party.update_view(units,0,[],[],0.)
    check(not party.figures[0].covered,"clear ray")
    await snap("actors-control")
    wall.visible=true
    await snap("actors-wall")

func field():
    var game=load("res://main.tscn").instantiate()
    game.lab=true
    root.add_child(game)
    game.set_process(false)
    check(game.load_ok and not game.c.disk,"in-memory campaign")
    game.down()
    var j=game.j
    var b=j.b
    var origin=j.hero().pos
    var goal=game.g.places.fork
    var struck=false
    var alert=-1
    var engaged=-1
    var scores=[]
    b.order([0],goal)
    for i in 1000:
        var close=null
        var distance=INF
        for f in j.seen_actors:
            if f.id>=6 and f.hp>0 and f.pos.distance_to(j.hero().pos)<distance:
                close=f
                distance=f.pos.distance_to(j.hero().pos)
        if i==175:
            game.yaw=-.792
            game.size_m=10.
        if i==211:
            game.yaw=0.
            game.size_m=15.8
        if close==null and not j.hero().goal.is_finite() and engaged<0:
            b.order([0],game.g.vec(game.g.info.patrols[0].to))
        if close!=null:
            if engaged<0 and j.hero().target<0:b.order([0],close.pos,close.id)
            if alert<0 and distance<10.:alert=i
            if distance<2.8:
                if engaged<0:
                    engaged=i
                    game.command("q",close.pos)
                    game.command("e",close.pos)
                game.cursor=game.screen(close.pos,.7)
                game.firing=true
                struck=true
            else:game.firing=false
        var start=Time.get_ticks_usec()
        game._process(STEP)
        scores.append(Time.get_ticks_usec()-start)
        if i in [175,182,189,196,203]:await snap("actors-stride"+str(i))
        if alert>=0 and i==alert+6:await snap("actors-approach")
        if alert>=0 and i==alert+24:await snap("actors-blast")
        if engaged>=0 and i==engaged+7:await snap("actors-impact")
        if engaged>=0 and i==engaged+34:await snap("actors-guard")
        if engaged>=0 and i==engaged+53:break
        if i%12==0:await process_frame
    scores.sort()
    print("ACTORS field ticks ",scores.size()," metres ",j.hero().pos.distance_to(origin),
        " alert ",alert," combat ",engaged," main thread process median us ",scores[scores.size()/2])
    check(origin.distance_to(j.hero().pos)>10.,"party crossed the gallery")
    check(alert>=0 and struck,"encounter")
    game.queue_free()
    await process_frame

func _run():
    await fixture()
    await field()
    print("ACTORS checks ",checks," failures ",failures)
    quit(1 if failures>0 else 0)
