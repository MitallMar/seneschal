from measure import *

assert stage in ("replay", "restored")
print(send("spawn", "studio", "setup", "expose")[:40])
for asset in ("ABP_Epic", "ABP_Gait"):
    print(
        send(
            tail=f"""body.set_anim_instance_class(u.load_asset(base+"/{asset}").generated_class())
body.get_anim_instance().get_class().get_name()"""
        )
    )
    rows = []
    for speed in [0, 120, 280, 320, 120, 0]:
        send(
            tail=f"body.get_anim_instance().set_editor_property('GaitSpeed',{speed}.0)"
        )
        time.sleep(0.35)
        row = json.loads(
            send(
                tail="""i=body.get_anim_instance()
[i.get_class().get_name(),i.get_editor_property("GaitSpeed"),str(i.call_method("GetCurrentStateName",(0,))),[i.call_method("GetInstanceStateWeight",(0,n)) for n in range(3)]]"""
            )
        )
        assert row[0] == asset + "_C" and row[1] == speed
        rows.append(row)
    states = [x[2] for x in rows]
    print(asset, states)
    (r / (asset + ".json")).write_text(json.dumps(rows))
    assert states == [
        "Idle",
        "Walk",
        "Walk" if stage == "replay" else "Run",
        "Run",
        "Walk",
        "Idle",
    ]
    assert all(max(x[-1]) > 0.999 for x in rows)
print(
    send(
        tail="""pawn=g.get_player_pawn(world,0)
[str(pawn),str(pawn.get_movement_component()) if pawn else None,dirty()]"""
    )
)
