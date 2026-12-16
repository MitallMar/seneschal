def run(tag, queue):
    world = ed.get_editor_world()
    cache = "pcg.Cache.Editor.Enabled"
    old = u.SystemLibrary.get_console_variable_int_value(cache)
    assert old == 1
    directory = work / tag
    directory.mkdir()
    ds = json.loads((work / "sets.json").read_text())
    pcg = u.get_editor_subsystem(u.PCGEditorSubsystem)

    def build(key, method, trial):
        graph = u.new_object(u.PCGGraph)
        src, settings = graph.add_node_of_type(u.PCGCreatePointsSettings)
        pts = []
        for i, v in enumerate(ds[key]["points"]):
            q = u.PCGPoint()
            q.set_editor_property("seed", i + 1)
            q.set_editor_property("steepness", 1.0)
            q.set_editor_property(
                "transform", u.Transform(location=[a * 100 for a in v])
            )
            q.set_editor_property("bounds_min", u.Vector(-225, -225, -1000))
            q.set_editor_property("bounds_max", u.Vector(225, 225, 1000))
            pts.append(q)
        if method == "ex":
            pts.reverse()
        settings.set_editor_property("points_to_create", pts)
        dst, pruner = graph.add_node_of_type(
            u.PCGExSelfPruningSettings if method == "ex" else u.PCGSelfPruningSettings
        )
        if method == "ex":
            pruner.set_editor_property("randomize", False)
        else:
            params = pruner.get_editor_property("parameters")
            params.set_editor_property("randomized_pruning", False)
            params.set_editor_property("pruning_type", u.PCGSelfPruningType.ALL_EQUAL)
            pruner.set_editor_property("parameters", params)
        assert graph.add_edge(src, "Out", dst, "In")
        assert graph.add_edge(dst, "Out", graph.get_output_node(), "Out")
        inst = pcg.spawn_graph_instance(
            graph, "Test_" + tag + str(trial), u.Transform()
        )
        source = inst.actor.get_component_by_class(u.PCGComponent)

        def read():
            return json.loads(pcg.get_node_data_view(source, dst, "Out", "", 0, 2000))

        return graph, source, read

    trial = 0
    phase = "start"

    def tick(dt):
        nonlocal \
            phase, \
            trial, \
            graph, \
            source, \
            read, \
            job, \
            start, \
            arm, \
            initiated, \
            elapsed, \
            ready
        try:
            now = time.perf_counter()
            key, method = queue[trial]
            if phase == "start":
                start = now
                graph, source, read = build(key, method, trial)
                initial = read()
                arm = time.perf_counter()
                phase = "armed"
                return
            if now - start > 25:
                raise TimeoutError(phase)
            if phase == "armed":
                if now - arm < 0.5:
                    return
                initiated = time.perf_counter()
                job = pcg.execute_graph_instance(source)
                phase = "running"
                return
            if phase == "running":
                if not job.is_complete:
                    return
                elapsed = time.perf_counter() - initiated
                phase = "waiting"
            t = time.perf_counter()
            view = read()
            if "pending" in str(view):
                return
            ready = time.perf_counter()
            if "totalElements" not in view:
                raise RuntimeError(str(view)[:450])
            result = dict(
                key=key,
                method=method,
                view=view,
                setup=arm - start,
                exec=elapsed,
                read=ready - t,
                wait=ready - initiated,
            )
            (directory / (str(trial) + ".json")).write_text(json.dumps(result))
            u.log("GROVE_DONE " + str((tag, key, method, trial, view["totalElements"])))
            trial += 1
            if trial < len(queue):
                phase = "start"
                return
            (directory / "complete").write_text(str(trial))
        except Exception:
            (directory / "error.txt").write_text(traceback.format_exc())
            u.log_error(traceback.format_exc())
        u.unregister_slate_post_tick_callback(handle)
        u.SystemLibrary.execute_console_command(world, cache + " " + str(old))

    graph = source = read = job = start = arm = initiated = elapsed = ready = None
    u.SystemLibrary.execute_console_command(world, cache + " 0")
    assert u.SystemLibrary.get_console_variable_int_value(cache) == 0
    handle = u.register_slate_post_tick_callback(tick)


if series == "measure":
    order = ["plan11", "grove11", "plan12", "grove12", "plan13", "grove13"]
elif series == "corridor":
    order = ["clear11", "clear12", "clear13"]
else:
    raise ValueError(series)
run(
    series,
    [
        (k, m)
        for n in range(4)
        for k in order
        for m in (["ex", "native"] if n % 2 == 0 else ["native", "ex"])
    ],
)
