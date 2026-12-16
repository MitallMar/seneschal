from remote import *

tool = "AnimBlueprintToolset.AnimBlueprintDslToolset"
path = "/Game/BenchAnna/ABP_Gait"
instance, call = control.forest.connect()
assert int(instance["processId"]) == pid


def dsl(name, **args):
    return json.loads(
        call("call_tool", toolset_name=tool, tool_name=name, arguments=args)
    )


if __name__ == "__main__":
    print(py("editor()\ndirty()"))
    for name, obj in json.loads(
        call(
            "describe_tools",
            tool_names=[tool + "." + n for n in ["Docs", "Write", "Read", "Schema"]],
        )
    )["tools"].items():
        print(name, str(obj.get("inputSchema"))[:850])
    doc = dsl("Docs")
    print(str(doc)[:180])
    (r / "docs.txt").write_text(max((str(x) for x in doc.values()), key=len))
