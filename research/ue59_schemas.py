"""Read UE 5.9 MCP schemas on loopback. Never dispatch an editor tool."""
import argparse
import itertools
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


def inspect(project):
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
    print(project.name, info["engineVersion"], *names)
    if "describe_tools" not in names:
        raise SystemExit("No describe_tools")
    result = rpc("tools/call", dict(name="describe_tools", arguments=dict(tool_names=CHECK)))
    if result.get("isError"):
        raise RuntimeError(result["content"])
    found = json.loads(result["content"][0]["text"])["tools"]
    for name in CHECK:
        print("OK" if name in found else "MISSING", name)
    return 0 if all(name in found for name in CHECK) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Expected open .uproject file")
    raise SystemExit(inspect(parser.parse_args().project))
