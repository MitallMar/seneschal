"""Отдельный пульт на основе forest59_mcp. Принимает только запущенный полигон."""

import json
import sys
import urllib.request
from pathlib import Path
from itertools import count

PROJECT = "C:/Polyana/Unreal/Grass59_1312/GrassLab.uproject"
WORK = Path("C:/Polyana/_work/Grass59_1312")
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
            clientInfo=dict(name="GrassLab", version="1"),
        ),
    )
    instance = init["_meta"]["com.epicgames.unrealengine/instance"]
    if not instance["engineVersion"].startswith("5.9.0-") or not Path(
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
    i, call = connect()
    pid = int((WORK / "pid").read_text())
    if int(i["processId"]) != pid:
        raise RuntimeError(i)
    pre = f"""import unreal as u, os, runpy, json, sys
from pathlib import Path
assert os.getpid()=={pid}
work=Path('{WORK.as_posix()}')
lab=Path('{PROJECT}').parent
def check(prefix,paths):
    return runpy.run_path('C:/Users/Admin/.codex/skills/unreal-editor-automation/scripts/guard.py')['require_copy'](
        'C:/Polyana/Unreal/Forest59_1212/Polyana.uproject', '{PROJECT}', '5.9', prefix,paths)
assert check('/Game/Lab',['/Game/Lab/L_Grass'])[1].startswith('5.9.0-')
assert all('unreal/polyana/' not in str(p).replace(chr(92),'/').lower() for p in sys.path)
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
lev=u.get_editor_subsystem(u.LevelEditorSubsystem)
act=u.get_editor_subsystem(u.EditorActorSubsystem)
lib=u.EditorAssetLibrary
"""
    content = (
        pre
        + "".join(Path(s).read_text(encoding="utf-8-sig") + "\n" for s in sys.argv[1:])
        + sys.stdin.read()
    )
    reply = call(
        "call_tool",
        toolset_name=TOOLS,
        tool_name="execute_python",
        arguments=dict(script=dict(content=content, language="Python")),
    )
    print(json.loads(reply).get("returnValue", reply))
