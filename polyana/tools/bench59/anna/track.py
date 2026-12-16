from measure import *

tag = sys.argv[2]
assert tag.isalnum() and not (r / tag).exists()
film = tag in ("walk", "final")
if film:
    helpers = (
        (w / "studio.py").read_text(encoding="utf-8-sig").split("# Studio floor")[0]
    )
    send(
        "spawn",
        tail=helpers
        + """
for i in range(-2,15):
    for x in (-48,48):
        block((x,i*100,500),(.36,.025,.002),(.52,.63,.66))
        for j in (25,50,75):
            block((x,i*100+j,500),(.105,.014,.002),(.24,.34,.39))
""",
    )
code = """
def track(tag,film,delta):
    inst=body.get_anim_instance()
    assert inst.get_class().get_name()=="ABP_Gait_C"
    assert body.get_material(0).get_name().startswith("MID_M_Suit")
    camera=pc.get_view_target()
    assert isinstance(camera,u.CameraActor)
    objs=[actor,camera,*g.get_all_actors_of_class(world,u.PointLight)]
    origins=[a.get_actor_location() for a in objs]
    assert abs(origins[0].y)<.01 and all(a.root_component.mobility==u.ComponentMobility.MOVABLE for a in objs)
    def move(y):
        for a,p in zip(objs,origins):
            a.set_actor_location(u.Vector(p.x,p.y+y,p.z),False,False)
    speeds=[0]*30+[6*i for i in range(1,16)]+[90]*90+[90+2*i for i in range(1,16)]+[120]*(135+delta)+[120-6*i for i in range(1,21)]+[0]*25
    out=work/tag
    out.mkdir()
    rows=[]
    n=0
    y=0
    start=time.monotonic()
    def tick(dt):
        nonlocal n,y
        try:
            assert ed.get_game_world()==world and time.monotonic()-start<240
            if n==len(speeds):
                u.unregister_slate_post_tick_callback(handle)
                move(0)
                (out/"rows.json").write_text(json.dumps(rows))
                return
            state=str(inst.call_method("GetCurrentStateName",(0,)))
            weights=[inst.call_method("GetInstanceStateWeight",(0,i)) for i in range(3)]
            joints={b:body.get_socket_location(b).to_tuple() for b in ["foot_l","foot_r","ball_l","ball_r","pelvis","head","root"]}
            rows.append(dict(n=n,t=g.get_time_seconds(world),speed=inst.get_editor_property("GaitSpeed"),pos=actor.get_actor_location().to_tuple(),state=state,weights=weights,joints=joints,head=face.get_socket_location("head").to_tuple(),elf=face.get_post_process_instance().get_curve_value('AnnaElf')))
            if film:cmd("shot -nosuffix filename="+(out/("f%04d.png"%n)).as_posix())
            n+=1
            if n<len(speeds):
                speed=speeds[n]
                inst.set_editor_property("GaitSpeed",float(speed))
                y+=speed/30
                move(y)
        except Exception:
            u.unregister_slate_post_tick_callback(handle)
            (out/"error.txt").write_text(traceback.format_exc())
    handle=u.register_slate_post_tick_callback(tick)
"""
delta = int(sys.argv[3]) if len(sys.argv) > 3 else 0
assert -33 <= delta <= 33 and (not film or delta == (27 if tag == "final" else 0))
send(tail=code + f"\ntrack({tag!r},{film!r},{delta})")
for _ in range(500):
    time.sleep(0.5)
    if (r / tag / "error.txt").exists():
        raise RuntimeError((r / tag / "error.txt").read_text())
    if (r / tag / "rows.json").exists():
        break
else:
    raise TimeoutError(tag)
if film:
    assert len(list((r / tag).glob("f*.png"))) == 330 + delta
