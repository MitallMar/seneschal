"""Пульт для открытой копии Анны в UE 5.9. Запускает задачу отдельного процесса."""

import json
import sys
import urllib.request
from pathlib import Path
from itertools import count

PROJECT = "C:/Polyana/00/03_Codex/Anna_C1/UE59_Chin01B/AnnaC1.uproject"
MAP = "/Engine/Maps/Entry.Entry"
TOOLS = "editor_toolset.toolsets.python_scripting.PythonScriptingTools"


def connect():
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    ids = count(1)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def rpc(method, params, notify=False):
        data = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            data["id"] = next(ids)
        req = urllib.request.Request(
            "http://127.0.0.1:8000/mcp", json.dumps(data).encode(), headers
        )
        with opener.open(req, timeout=20) as response:
            sid = response.headers.get("Mcp-Session-Id")
            if sid:
                headers["Mcp-Session-Id"] = sid
            if notify:
                return
            raw = response.read().decode().strip()
            for line in raw.split("data: ") if raw.startswith(("data:", "event:")) else [raw]:
                line = line.strip()
                if not line.startswith("{"):
                    continue
                reply = json.loads(line)
                if reply.get("id") == data["id"]:
                    if "error" in reply:
                        raise RuntimeError(reply["error"])
                    return reply["result"]
            raise RuntimeError("Нет ответа MCP. Перед повтором проверить состояние сцены.")

    init = rpc(
        "initialize",
        dict(
            protocolVersion="2025-11-25",
            capabilities={},
            clientInfo=dict(name="Chin01B", version="1"),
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
    folder = Path(__file__).resolve().parent / sys.argv[1]
    assert folder.parent == Path(__file__).resolve().parent and folder.name.isidentifier()
    pid = int((folder / "pid").read_text())
    instance, call = connect()
    assert int(instance["processId"]) == pid
    code = f"""import unreal as ue,runpy
editor=ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
assert editor.get_editor_world().get_path_name()=='{MAP}' and editor.get_game_world() is None
assert '-AnnaChin={folder.name} ' in ue.SystemLibrary.get_command_line()
job=runpy.run_path('{folder.as_posix()}/driver.py')
job['run']"""
    print(
        call(
            "call_tool",
            toolset_name=TOOLS,
            tool_name="execute_python",
            arguments=dict(script=dict(content=code, language="Python")),
        )
    )
