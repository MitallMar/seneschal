"""Перечень возможностей отдельного Unreal Insights MCP без открытия трассы."""
import json
from pathlib import Path
import subprocess
import sys

exe = (Path(sys.argv[1]) if len(sys.argv)>1 else
       Path.home() / "Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealInsightsMCP.exe")
messages = [
    dict(id=1, method="initialize", params=dict(protocolVersion="2025-11-25",
         capabilities={}, clientInfo=dict(name="inventory", version="1"))),
    dict(method="notifications/initialized"),
    dict(id=2, method="tools/list", params={}),
    dict(id=3, method="tools/call", params=dict(name="list_toolsets", arguments={})),
]
payload = "".join(json.dumps(dict(jsonrpc="2.0", **msg))+"\n" for msg in messages)
p = subprocess.run([exe], input=payload.encode(), capture_output=True, timeout=15,
                   check=True, creationflags=subprocess.CREATE_NO_WINDOW)
data = [json.loads(line) for line in p.stdout.splitlines() if line.startswith(b"{")]
results = {r["id"]: r["result"] for r in data if "id" in r}
print([t["name"] for t in results[2]["tools"]])
if results[3].get("isError"):
    raise RuntimeError(results[3]["content"])
print(results[3]["content"][0]["text"])
