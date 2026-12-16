def run(tag, film=False):
    inst = body.get_anim_instance()
    assert inst.get_class().get_name() == "ABP_Gait_C"
    assert body.get_material(0).get_name().startswith("MID_M_Suit")
    camera = pc.get_view_target()
    assert isinstance(camera, u.CameraActor)
    matrix = [
        (0, "Idle"),
        ((120 if tag == "recheck" else 145), "Walk"),
        (345, "Run"),
        ((120 if tag == "recheck" else 145), "Walk"),
        (0, "Idle"),
    ]
    out = work / tag
    out.mkdir()
    rows = []
    n = 0
    start = time.monotonic()
    size = 60 if film else 155

    def tick(dt):
        nonlocal n
        try:
            assert ed.get_game_world() == world and time.monotonic() - start < 240
            step, j = divmod(n, size)
            speed, goal = matrix[step]
            key = tag + str(step)
            if j == 0:
                inst.set_editor_property("GaitSpeed", float(speed))
            state = str(inst.call_method("GetCurrentStateName", (0,)))
            weights = [
                inst.call_method("GetInstanceStateWeight", (0, i)) for i in range(3)
            ]
            joints = {
                b: body.get_socket_location(b).to_tuple()
                for b in [
                    "foot_l",
                    "foot_r",
                    "ball_l",
                    "ball_r",
                    "pelvis",
                    "head",
                    "hand_l",
                    "hand_r",
                    "root",
                ]
            }
            rows.append(
                dict(
                    n=n,
                    t=g.get_time_seconds(world),
                    speed=inst.get_editor_property("GaitSpeed"),
                    goal=goal,
                    state=state,
                    weights=weights,
                    joints=joints,
                    head=face.get_socket_location("head").to_tuple(),
                    elf=face.get_post_process_instance().get_curve_value("AnnaElf"),
                    lod=[
                        body.get_predicted_lod_level(),
                        face.get_predicted_lod_level(),
                    ],
                    view=g.get_player_camera_manager(world, 0)
                    .get_camera_location()
                    .to_tuple(),
                )
            )
            if film:
                cmd("shot -nosuffix filename=" + (out / ("f%04d.png" % n)).as_posix())
            else:
                if j == 40:
                    u.log("A4_BEGIN_" + key)
                    cmd("csvprofile frames=90")
                if j == 130:
                    u.log("A4_END_" + key)
                if j == 138:
                    cmd("shot -nosuffix filename=" + (out / (key + ".png")).as_posix())
            n += 1
            if n == size * len(matrix):
                (out / "rows.json").write_text(json.dumps(rows))
                u.unregister_slate_post_tick_callback(handle)
        except Exception:
            u.unregister_slate_post_tick_callback(handle)
            (out / "error.txt").write_text(traceback.format_exc())

    handle = u.register_slate_post_tick_callback(tick)
