"""Inspect UE 5.9 on loopback. Only explicit modes dispatch fixed read-only calls."""
import argparse
import itertools
import sys
import json
from pathlib import Path
import urllib.request

CHECK = """
PerfToolset.GpuProfilerToolset.triggerGPUProfile
PerfToolset.StatsToolset.getFrameTimings
PerfToolset.CsvProfilerToolset.reduceStat
PerfToolset.CsvProfilerToolset.topStats
PerfToolset.MemoryToolset.getProcessMemory
SceneCaptureToolset.SceneCaptureToolset.captureGameViewport
SceneCaptureToolset.SceneCaptureToolset.recordViewport
DataflowAgent.DataflowAgentToolset.executeNodeFunction
PCGToolset.PCGToolset.getNodeDataView
ChaosClothAssetToolset.ChaosClothAssetToolset.getLiveClothSimulationStats
AutomationTestToolset.AutomationTestToolset.runTests
SlateInspectorToolset.SlateInspectorToolset.waitFor
""".split()


def inspect(project, mode="check", query=None):
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    ids = itertools.count(1)

    def rpc(method, params, notify=False):
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            msg["id"] = next(ids)
        req = urllib.request.Request("http://127.0.0.1:8000/mcp", json.dumps(msg).encode(), headers)
        with opener.open(req, timeout=10) as response:
            if sid := response.headers.get("Mcp-Session-Id"):
                headers["Mcp-Session-Id"] = sid
            if notify:
                return
            raw = response.read().decode().strip()
        frames = [raw] if raw.startswith("{") else [s[5:] for s in raw.splitlines() if s.startswith("data:")]
        for frame in frames:
            reply = json.loads(frame)
            if reply.get("id") == msg["id"]:
                if "error" in reply:
                    raise RuntimeError(reply["error"])
                return reply["result"]
        raise RuntimeError("Missing MCP response")

    init = rpc("initialize", dict(protocolVersion="2025-11-25", capabilities={},
                                  clientInfo=dict(name="schema-check", version="1")))
    info = init["_meta"]["com.epicgames.unrealengine/instance"]
    if not info["engineVersion"].startswith("5.9.") or not project.samefile(info["projectFile"]):
        raise SystemExit("Different project or engine. Stopped before discovery.")
    rpc("notifications/initialized", {}, True)
    names = sorted(t["name"] for t in rpc("tools/list", {})["tools"])
    print(project.name, info["engineVersion"], *names, file=sys.stderr)
    if "describe_tools" not in names:
        raise SystemExit("No describe_tools")

    def request(name, **args):
        result = rpc("tools/call", dict(name=name, arguments=args))
        if result.get("isError"):
            raise RuntimeError(result["content"])
        return result["content"][0]["text"]

    if mode == "find":
        if not query:
            raise SystemExit("Provide a search term")
        for line in request("list_toolsets").splitlines():
            if line.startswith("- ") and query.casefold() in line.split(":")[0].casefold():
                print(line[:200])
        return 0
    if mode in ("set", "schema"):
        if not query:
            raise SystemExit("Provide the fully qualified name")
        if mode == "set":
            print(request("describe_toolsets", toolset_names=[query]))
        else:
            print(request("describe_tools", tool_names=[query]))
        return 0
    if mode in ("stats", "gpu"):
        tasks = {
            "stats": {"PerfToolset.StatsToolset.getFrameTimings": {},
                      "PerfToolset.MemoryToolset.getProcessMemory": {}},
            "gpu": {"PerfToolset.GpuProfilerToolset.triggerGPUProfile": {"minInclusiveMs": 0.3}},
        }[mode]
        schemas = json.loads(request("describe_tools", tool_names=list(tasks)))["tools"]
        for key in tasks:
            annotations = schemas[key]["annotations"]
            if annotations.get("accessMode") != "read" or annotations.get("readOnlyHint") is not True:
                raise SystemExit("Missing read-only annotation: " + key)
        for key, args in tasks.items():
            group, method = key.rsplit(".", 1)
            print(request("call_tool", toolset_name=group, tool_name=method, arguments=args))
        return 0
    found = json.loads(request("describe_tools", tool_names=CHECK))["tools"]
    for name in CHECK:
        print("OK" if name in found else "MISSING", name)
    return 0 if all(name in found for name in CHECK) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Expected open .uproject file")
    parser.add_argument("mode", nargs="?", default="check",
                        choices=["check", "find", "set", "schema", "stats", "gpu"])
    parser.add_argument("query", nargs="?")
    args = parser.parse_args()
    raise SystemExit(inspect(args.project, args.mode, args.query))
