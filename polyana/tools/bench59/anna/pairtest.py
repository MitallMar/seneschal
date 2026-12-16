from dsl import *
import re, uuid

p, k = clients()
mode = sys.argv[2]
assert mode in ("change", "check", "restore", "baseline")
epic = "/Game/BenchAnna/ABP_Epic"
basegraph = (w / "stride/stable.dsl").read_text()
assert basegraph.count("260.0") == 1
altered = basegraph.replace("260.0", "300.0")


def read(a):
    return dsl("Read", assetPath=a)["returnValue"]["dsl"]


assert py('editor()\nguard(["ABP_Epic","ABP_Gait"])\ndirty()') == "[]"
for a in (epic, path):
    current = read(a)
    target = altered if mode in ("change", "check") else basegraph
    if mode in ("check", "baseline"):
        assert current == target
        print(a, mode, "verified")
        continue
    if current == target:
        continue
    assert current == (basegraph if mode == "change" else altered)
    f = r / (mode + a.split("/")[-1] + ".json")
    assert not f.exists()
    if a == epic:
        t = time.perf_counter()
        response = dsl("Write", assetPath=a, dsl=target)
        status = py("""editor()
a=u.load_asset(base+"/ABP_Epic")
u.BlueprintEditorLibrary.compile_blueprint(a)
assert u.EditorAssetLibrary.save_loaded_asset(a,False)
dirty()""")
        elapsed = time.perf_counter() - t
        assert status == "[]"
    else:
        assert sys.argv[3] == "--approved-gait-only"
        graph = "AnimGraph/Locomotion/Walk->Run"
        info = json.loads(
            k.call("read_blueprint", blueprint=path, graph=graph, mode="describe")
        )["data"]
        (node,) = re.findall(
            r"(K2Node_PromotableOperator_\d+): float > float", info["description"]
        )
        label = "Gait" + uuid.uuid4().hex[:12]

        def cmd(s):
            py(
                "u.SystemLibrary.execute_console_command(editor(),"
                + repr("KismetAI.Authority." + s)
                + ")"
            )

        try:
            cmd("Grant mcp edit " + path + " " + label)
            t = time.perf_counter()
            response = json.loads(
                k.call(
                    "edit_blueprint",
                    blueprint=path,
                    graph=graph,
                    expected_revision=info["asset_revision"],
                    atomic=True,
                    operations=[
                        dict(
                            action="set_pin_default",
                            node=node,
                            pin="B",
                            value="300.0" if mode == "change" else "260.0",
                        )
                    ],
                )
            )
            elapsed = time.perf_counter() - t
        finally:
            cmd("Revoke " + label)
    print(a, elapsed, str(response)[:500])
    f.write_text(json.dumps(dict(seconds=elapsed, result=response)))
    assert read(a) == target and py("editor()\ndirty()") == "[]"
