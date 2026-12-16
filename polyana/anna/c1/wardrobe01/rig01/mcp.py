"""Пульт для открытой копии Анны в UE 5.9. Запускает задачу отдельного процесса."""

import json
import sys
import urllib.request
from pathlib import Path
from itertools import count

PROJECT = "C:/Polyana/_work/Anna_E01/Copy/AnnaC1.uproject"
MAP = "/Game/Tests/L_Anna_C1.L_Anna_C1"
TOOLS = "editor_toolset.toolsets.python_scripting.PythonScriptingTools"


def connect():
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    ids = count(1)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def rpc(method, params, notify=False):
        data = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            data["id"] = next(ids)
        req = urllib.request.Request(
            "http://127.0.0.1:8000/mcp", json.dumps(data).encode(), headers
        )
        with opener.open(req, timeout=100) as response:
            sid = response.headers.get("Mcp-Session-Id")
            if sid:
                headers["Mcp-Session-Id"] = sid
            if notify:
                return
            raw = response.read().decode().strip()
            for line in (
                raw.split("data: ") if raw.startswith(("data:", "event:")) else [raw]
            ):
                line = line.strip()
                if not line.startswith("{"):
                    continue
                reply = json.loads(line)
                if reply.get("id") == data["id"]:
                    if "error" in reply:
                        raise RuntimeError(reply["error"])
                    return reply["result"]
            raise RuntimeError(
                "Нет ответа MCP. Перед повтором проверить состояние сцены."
            )

    init = rpc(
        "initialize",
        dict(
            protocolVersion="2025-11-25",
            capabilities={},
            clientInfo=dict(name="Body01", version="1"),
        ),
    )
    instance = init["_meta"]["com.epicgames.unrealengine/instance"]
    if not instance["engineVersion"].startswith("5.9.") or not Path(
        instance["projectFile"]
    ).samefile(PROJECT):
        raise RuntimeError("Открыт другой проект или версия Unreal")
    rpc("notifications/initialized", {}, True)

    def call(name, **args):
        reply = rpc("tools/call", dict(name=name, arguments=args))
        if reply.get("isError"):
            raise RuntimeError(reply["content"])
        return reply["content"][0]["text"]

    return instance, call


if __name__ == "__main__":
    root = Path(__file__).parent
    instance, call = connect()
    print(instance["processId"], instance["projectFile"], instance["engineVersion"])
    assert int(instance["processId"]) == int((root / "pid").read_text())
    code = f"""import unreal as u,runpy
from pathlib import Path
w=Path('{root.as_posix()}')
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
world=editor.get_game_world() if {sys.argv[1] == "end.py"} else editor.get_editor_world()
assert world.get_path_name()=='{MAP.replace("/L_Anna", "/UEDPIE_0_L_Anna") if sys.argv[1] == "end.py" else MAP}'
assert '-AnnaE01' in u.SystemLibrary.get_command_line()
guard=runpy.run_path(str(Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'))['require_copy']
print(guard(Path('C:/Polyana/00/03_Codex/Anna_C1/UE59_Chin01B/AnnaC1.uproject'),Path('{PROJECT}'),'5.9','/Game/Tests',['/Game/Tests/L_Anna_C1']))
tools=u.get_editor_subsystem(u.EditorActorSubsystem)
actor,=[a for a in tools.get_all_level_actors() if 'BP_MHC_Anna_C1_Full' in a.get_name()]
parts={{x.get_name():x for x in actor.get_components_by_class(u.SkeletalMeshComponent)}}
body,face=parts['Body'],parts['Face']
for scope, names in [
    ('MetaHumans',['Common/Body/ABP_Body_PostProcess','MHC_Anna_C1_Full/Body/SKM_MHC_Anna_C1_Full_BodyMesh','Common/Female/Medium/NormalWeight/Body/metahuman_base_skel']),
    ('Wardrobe',['OutfitC'])]:
    prefix='/Game/'+scope
    guard(Path('C:/Polyana/00/03_Codex/Anna_C1/UE59_Chin01B/AnnaC1.uproject'),Path('{PROJECT}'),'5.9',prefix,[prefix+'/'+n for n in names])
"""
    if sys.argv[1] == "end.py":
        code = code.split("tools=u.get_editor_subsystem")[0]
    elif sys.argv[1]:
        code += "assert editor.get_game_world() is None\n"
    code += (root / sys.argv[1]).read_text(encoding="utf-8-sig")
    print(
        call(
            "call_tool",
            toolset_name=TOOLS,
            tool_name="execute_python",
            arguments=dict(script=dict(content=code, language="Python")),
        )
    )
