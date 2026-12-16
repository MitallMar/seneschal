from measure import *

p, k = clients()
out = r / ("play" + sys.argv[2] + ".json")
assert stage == "restored" and sys.argv[2].isalnum() and not out.exists()
reuse = sys.argv[2].startswith("reuse")
if reuse:
    connection = control.forest.connect()
    assert int(connection[0]["processId"]) == pid
    control.forest.connect = lambda: connection
data = []


def pw(method, **kw):
    reply = json.loads(p.call("call", method=method, args=kw))
    assert "error" not in reply, reply
    return reply


def wait(active):
    for i in range(60):
        try:
            if json.loads(py("ed.get_game_world() is not None").lower()) == active:
                return i + 1
        except RuntimeError as err:
            if "running a slow task" not in str(err):
                raise
        time.sleep(0.15)
    raise TimeoutError


def trial(kind):
    pinmode = kind == "pin"
    assert py("editor()\ndirty()") == "[]"
    t = time.perf_counter()
    if pinmode:
        assert pw("editor.play")["pieActive"]
    else:
        py("editor()\nlev.editor_request_begin_play()")
    polls = wait(True)
    begin = time.perf_counter() - t
    time.sleep(0.5)
    pawn, tr, inside = json.loads(send("spawn", "checkpoint"))
    assert not inside and all(
        x.startswith("/Game/Tests/UEDPIE_0_L_Anna_C1.") for x in [pawn, tr]
    )
    time.sleep(0.25)
    setup = """pawn=g.get_player_pawn(world,0)
zone,=g.get_all_actors_of_class(world,u.TriggerBox)
"""
    observe = "[pawn.get_actor_location().to_tuple(),zone.is_overlapping_actor(pawn)]"

    def invoke(obj, fn, **kwargs):
        return pw("object.call_function", objectPath=obj, function=fn, args=kwargs)

    rows = []
    for dx, dy, x, y, hit in [
        (0, 1, 0, 160, False),
        (0, -1, 0, 0, False),
        (1, 0, 160, 0, True),
        (-1, 0, 0, 0, False),
    ]:
        t = time.perf_counter()
        if pinmode:
            assert invoke(
                pawn,
                "AddMovementInput",
                WorldDirection=dict(X=dx, Y=dy, Z=0),
                ScaleValue=1,
                bForce=False,
            )["void"]
        else:
            send(
                tail=setup + f"pawn.add_movement_input(u.Vector({dx},{dy},0),1.0,False)"
            )
        act = time.perf_counter() - t
        time.sleep(0.6)
        t = time.perf_counter()
        if pinmode:
            pos = invoke(pawn, "K2_GetActorLocation")["returnValue"]
            inside = invoke(tr, "IsOverlappingActor", Other=pawn)["returnValue"]
        else:
            pos, inside = json.loads(send(tail=setup + observe))
        read = time.perf_counter() - t
        assert (
            inside == hit and max(abs(i - j) for i, j in zip(pos, [x, y, 3500])) < 0.01
        ), (kind, pos, inside)
        if pinmode:
            assert json.loads(send(tail=setup + observe)) == [pos, inside]
        else:
            assert invoke(tr, "IsOverlappingActor", Other=pawn)["returnValue"] == hit
        rows.append([pos, inside, act, read])
    send("reset")
    t = time.perf_counter()
    if pinmode:
        assert not pw("editor.stop")["pieActive"]
    else:
        py("lev.editor_request_end_play()")
    ends = wait(False)
    stop = time.perf_counter() - t
    assert py("editor()\ndirty()") == "[]"
    print(kind, begin, stop, polls, ends, [row[1] for row in rows], flush=True)
    data.append(dict(kind=kind, begin=begin, stop=stop, polls=[polls, ends], rows=rows))
    out.write_text(json.dumps(data))


for name in ["pin", "python", "python", "pin"]:
    trial(name)
