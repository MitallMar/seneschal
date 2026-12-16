from drive import root, control, client, py, pin, read, init, json, sys, time


def run(tag, plan):
    assert tag.isalpha() and not (root / tag).exists()
    before = json.loads(control.run(init))
    c = client()
    assert pin(c, "pie_status")["count"] == 0
    active = pin(c, "play")
    assert active["pieActive"] and not active.get("alreadyPlaying")
    try:
        time.sleep(2)
        status = pin(c, "pie_status")
        assert (
            status["count"] == 1 and status["contexts"][0]["numPlayerControllers"] == 1
        )
        # На первом кадре PIE MegaMesh строит коллизии. Ожидаем только чтением.
        for _ in range(10):
            try:
                if float(py("g.get_time_seconds(ed.get_game_world())")) > 0.5:
                    break
            except (TimeoutError, RuntimeError) as exc:
                if not isinstance(
                    exc, TimeoutError
                ) and "running a slow task" not in str(exc):
                    raise
            time.sleep(3)
        else:
            raise TimeoutError("PIE loading")
        print(py(f"tag={tag!r}\nplan={plan!r}\n" + read("trial.py")), flush=True)
        for _ in range(1250):
            if (root / tag / "error.txt").exists():
                raise RuntimeError(read(tag + "/error.txt"))
            if (root / tag / "rows.json").exists():
                break
            time.sleep(0.5)
        else:
            raise TimeoutError()
    finally:
        pin(c, "stop")
        time.sleep(2)
        assert pin(c, "pie_status")["count"] == 0
        post = json.loads(
            control.run(
                init
                + '\nassert not any(cv(x) for x in ("r.GPUCsvStatsEnabled","r.Shadow.Virtual.AccumulateStats"))\nbefore()'
            )
        )
        assert before == post
        if (root / tag).is_dir():
            (root / tag / "restore.json").write_text(
                json.dumps([before, post, active, status])
            )


if __name__ == "__main__":
    tag = sys.argv[1]
    core = [
        ("G", 0),
        ("G", 783),
        ("H", 783),
        ("H", 200),
        ("H", 0),
        ("L", 200),
        ("D", 200),
        ("F", 200),
    ]
    if tag.startswith("reverse"):
        core.reverse()

    run(
        tag,
        [
            (v, m, k)
            for v in [0, 1]
            for m, k in [("G", 200), ("G", 200), *core, ("G", 200)]
        ],
    )
