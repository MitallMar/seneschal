"""Local UE 5.9 tools. Python 3.12 stdlib. No project or plugin selected implicitly."""

import argparse
import csv
import http.client
import itertools
import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path

BIN = Path.home() / "Epic Games/UE_5.9/Engine/Binaries/Win64"
PROTOCOL = {
    "protocolVersion": "2025-11-25",
    "capabilities": {},
    "clientInfo": {"name": "seneschal", "version": "1"},
}
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PYTOOLS = "editor_toolset.toolsets.python_scripting.PythonScriptingTools"


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def message(index, method, params):
    return dict(
        jsonrpc="2.0",
        method=method,
        params=params,
        **({} if index is None else {"id": index}),
    )


def unpack(reply):
    if "error" in reply:
        raise RuntimeError(str(reply["error"].get("message", "MCP error"))[:420])
    result = reply["result"]
    parts = [b["text"] for b in result["content"] if b.get("type") == "text"]
    text = "\n".join(parts)
    require(not result.get("isError"), text[:420])
    require(parts, "No text response")
    return text


def windows_from_file(path):
    if not path:
        return {}
    obj = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    require(
        isinstance(obj, dict) and 0 < len(obj) <= 256, "Expected 1..256 named intervals"
    )
    out = {}
    for key, v in obj.items():
        start = float(v.get("START", v.get("BEGIN")))
        end = float(v["END"])
        require(
            key and 0 <= start < end and math.isfinite(end), "Invalid interval " + key
        )
        out[key] = {"start_time": start, "end_time": end}
    return out


def trace(
    file,
    *,
    exe=BIN / "UnrealInsightsMCP.exe",
    windows=None,
    comparison=None,
    budget=1000 / 30,
    tolerance=0.15,
    gpu_summary=False,
):
    """One private stdio process per batch. Only reads a completed recording."""
    path = Path(file).resolve(strict=True)
    require(path.is_file() and path.suffix.lower() == ".utrace", "Expected .utrace")

    def stamp():
        return path.stat().st_size, path.stat().st_mtime_ns

    initial = stamp()
    require(
        initial[0] > 0
        and math.isfinite(budget)
        and budget > 0
        and math.isfinite(tolerance)
        and tolerance >= 0,
        "Invalid trace or thresholds",
    )
    spans = windows_from_file(windows)
    refs = {}
    if comparison:
        require(spans, "CSV needs named intervals")
        with Path(comparison).open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                key = row.get("key") or row["window"]
                value = float(row.get("gpu") or row["csv"])
                require(
                    key not in refs and math.isfinite(value) and value >= 0,
                    "Invalid CSV reference",
                )
                refs[key] = value
        require(set(refs) == set(spans), "CSV and intervals must have identical keys")
    tasks = [("initialize", PROTOCOL), ("notifications/initialized", {})]

    def add(name, **args):
        tasks.append(("tools/call", {"name": name, "arguments": args}))

    def query(group, name, **args):
        add(
            "call_tool",
            toolset_name="trace-" + group,
            tool_name="trace_" + name,
            arguments=args,
        )

    add(
        "trace_open",
        file_path=str(path),
        include_gpu=bool(spans) or gpu_summary,
        include_asset_loading=True,
        include_csv_frames=True,
    )
    query("cpu", "frame_summary")
    query("cpu", "hitch_analysis")
    query("assets", "asset_load_requests", top_n=5)
    if gpu_summary:
        query("gpu", "gpu_overview", budget_ms=budget)
    for interval in spans.values():
        query("gpu", "gpu_frame_summary", budget_ms=budget, top_n=4, **interval)
        query("assets", "asset_load_requests", top_n=4, **interval)
    payload = "".join(
        json.dumps(message(None if i == 1 else i, m, p)) + "\n"
        for i, (m, p) in enumerate(tasks)
    )
    proc = subprocess.run(
        [exe],
        input=payload.encode(),
        capture_output=True,
        timeout=240,
        creationflags=HIDDEN,
        check=True,
    )
    require(initial == stamp(), "Trace changed during analysis")
    replies = {}
    for line in proc.stdout.splitlines():
        if line.startswith(b"{"):
            row = json.loads(line)
            if "id" in row:
                require(row["id"] not in replies, "Duplicate response")
                replies[row["id"]] = row
    require(
        set(replies) == set(range(len(tasks))) - {1} and "result" in replies[0],
        "Incomplete Insights response",
    )
    answers = [json.loads(unpack(replies[i])) for i in range(2, len(tasks))]
    meta, frames, hitches, assets = answers[:4]
    require(meta.get("status") == "ok" and path.samefile(meta["file"]), "Wrong trace")
    require(
        "frame_count" in frames
        and "total_matched" in assets
        and hitches["total_frames"] == frames["frame_count"],
        "Missing or inconsistent trace channels",
    )
    result = {
        "trace": meta,
        "frames": frames,
        "hitches": hitches,
        "assets": assets,
        "windows": {},
    }
    if spans or gpu_summary:
        require(meta.get("has_gpu_data"), "GPU channel missing")
    if gpu_summary:
        result["gpu_overview"] = answers.pop(4)
    if not meta.get("has_asset_loading_data"):
        result["asset_warning"] = (
            "No asset loading channel. Zero requests are inconclusive."
        )
    for j, (key, interval) in enumerate(spans.items()):
        gpu, loads = answers[4 + j * 2 : 6 + j * 2]
        require(
            interval["end_time"] <= meta["duration_seconds"] + 0.01
            and gpu.get("gpu_frame_count", 0) > 0,
            "Empty or incomplete GPU interval: " + key,
        )
        row = dict(
            **interval,
            frames=gpu["gpu_frame_count"],
            gpu_ms=gpu["gpu_time_ms"],
            asset_requests=loads["total_matched"],
        )
        if refs:
            delta = abs(row["gpu_ms"]["p50"] - refs[key])
            row.update(
                csv_ms=refs[key], abs_diff_ms=round(delta, 6), review=delta > tolerance
            )
        result["windows"][key] = row
    if refs:
        result.update(
            tolerance_ms=tolerance,
            review=[k for k, v in result["windows"].items() if v["review"]],
        )
    return result


def owner(port, pid):
    require(0 < port <= 65535 and pid > 0, "Invalid PID or port")
    lines = (
        subprocess.check_output(
            ["netstat", "-ano", "-p", "tcp"], creationflags=HIDDEN, timeout=10
        )
        .decode(errors="replace")
        .splitlines()
    )
    owners = {
        int(a[4])
        for a in map(str.split, lines)
        if len(a) == 5 and a[1].endswith(":" + str(port)) and a[2].endswith(":0")
    }
    require(owners == {pid}, f"Port {port} is not owned by expected PID {pid}")


class Client:
    def __init__(self, port, pid, token_file=None):
        self.port, self.pid = port, pid
        self.ids = itertools.count(1)
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        owner(port, pid)
        if token_file:
            credential = token_file.read_text().strip()
            require(
                credential and not any(x.isspace() for x in credential),
                "Bad local credential",
            )
            self.headers["Authorization"] = "Bearer " + credential
        self.init = self.rpc("initialize", PROTOCOL)["result"]
        self.rpc("notifications/initialized", {}, True)

    def rpc(self, method, params, notify=False):
        idx = None if notify else next(self.ids)
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=45)
        try:
            conn.connect()
            owner(self.port, self.pid)
            conn.request(
                "POST", "/mcp", json.dumps(message(idx, method, params)), self.headers
            )
            res = conn.getresponse()
            require(200 <= res.status < 300, f"MCP HTTP {res.status}")
            sid = res.getheader("Mcp-Session-Id")
            if sid:
                self.headers["Mcp-Session-Id"] = sid
            raw = res.read().decode().strip()
        finally:
            conn.close()
        if notify:
            return
        for line in (
            [raw]
            if raw.startswith("{")
            else [s[5:] for s in raw.splitlines() if s.startswith("data:")]
        ):
            obj = json.loads(line.strip())
            if obj.get("id") == idx:
                return obj
        raise RuntimeError(
            "Missing MCP response. Check state before repeating an action."
        )

    def call(self, name, **args):
        return unpack(self.rpc("tools/call", {"name": name, "arguments": args}))


def check_project(project, pid, info):
    require(
        info["engineVersion"].startswith("5.9.")
        and int(info["processId"]) == pid
        and project.samefile(info["projectFile"]),
        "Wrong project, PID or engine",
    )


class Editor:
    """One explicit project, one editor instance. Optional adapters connect on demand."""

    def __init__(self, project, pid, port=8000):
        self.project = Path(project).resolve(strict=True)
        require(
            self.project.is_file() and self.project.suffix.lower() == ".uproject",
            "Expected .uproject",
        )
        self.pid = pid
        self.epic = Client(port, pid)
        self.info = self.epic.init["_meta"]["com.epicgames.unrealengine/instance"]
        check_project(self.project, pid, self.info)
        self._pin = None
        self._kismet = None

    def _python(self, body):
        pre = f"""import unreal as u, os, runpy
from pathlib import Path
if os.getpid()!={self.pid} or not Path(u.Paths.convert_relative_path_to_full(u.Paths.get_project_file_path())).samefile({str(self.project)!r}) or not u.SystemLibrary.get_engine_version().startswith('5.9.'):
    raise RuntimeError("Unexpected editor")
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
lev=u.get_editor_subsystem(u.LevelEditorSubsystem)
game=ed.get_game_world()
editor_world=None if game else ed.get_editor_world()
level=editor_world.get_path_name() if editor_world else None
save=u.EditorLoadingAndSavingUtils
def dirty():
    return sorted(p.get_path_name() for p in list(save.get_dirty_map_packages())+list(save.get_dirty_content_packages()))
"""
        reply = self.epic.call(
            "call_tool",
            toolset_name=PYTOOLS,
            tool_name="execute_python",
            arguments={"script": {"content": pre + body, "language": "Python"}},
        )
        return json.loads(reply)["returnValue"]

    def status(self):
        raw = self._python("""g=u.GameplayStatics
pawn=g.get_player_pawn(game,0) if game else None
[ level,lev.is_in_play_in_editor(),game.get_path_name() if game else "",g.get_time_seconds(game) if game else 0,pawn.get_path_name() if pawn else "",dirty()]""")
        level, playing, world, seconds, pawn, changes = json.loads(raw)
        if world:
            level = re.sub(r"/UEDPIE_[0-9]+_", "/", world, count=1)
        return {
            "project": str(self.project),
            "pid": self.pid,
            "engine": self.info["engineVersion"],
            "level": level,
            "playing": playing,
            "world": world,
            "seconds": seconds,
            "pawn": pawn,
            "dirty": changes,
        }

    def pin(self, method, **args):
        if self._pin is None:
            root = self.project.parent / "Saved/PinWright"
            self._pin = Client(
                int((root / "gateway-port").read_text()),
                self.pid,
                root / "gateway-token",
            )
        value = json.loads(self._pin.call("call", method=method, args=args))
        require("error" not in value and value.get("success", True), str(value)[:400])
        return value

    def kismet(self, port=8323, token_file=None):
        require(self._kismet is None, "Kismet client already connected")
        path = (
            Path(token_file)
            if token_file
            else Path(self.info["engineDirectory"]) / "Binaries/Win64/.kismet/mcp_token"
        )
        self._kismet = Client(port, self.pid, path)
        return self

    def _blueprint(self, name, **args):
        if self._kismet is None:
            self.kismet()
        result = json.loads(self._kismet.call(name, **args))
        require(
            result.get("success") is True,
            str(result.get("error", "Kismet refused operation"))[:400],
        )
        return result["data"]

    def read(self, asset, graph=None):
        require(
            re.fullmatch(r"/Game/(?:[\w-]+/)*[\w-]+", asset),
            "Expected /Game package without extension",
        )
        args = {"graph": graph, "mode": "describe"} if graph else {"mode": "overview"}
        return self._blueprint("read_blueprint", blueprint=asset, **args)

    def set_pin(
        self,
        asset,
        graph,
        node,
        pin,
        value,
        *,
        source,
        scope,
        revision,
        level,
        guard=None,
    ):
        """For an authorized copy only. The owner manages edit grants in Kismet."""
        require(
            all((graph, node, pin, revision, level)) and isinstance(value, str),
            "Incomplete pin edit",
        )
        source = Path(source).resolve(strict=True)
        guard = (
            Path(guard)
            if guard
            else Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py"
        )
        check = f"""if level!={level!r} or game or lev.is_in_play_in_editor() or dirty():
    raise RuntimeError("Expected specified map, stopped Play and clean packages")
runpy.run_path({str(guard.resolve(strict=True))!r})['require_copy']({str(source)!r},{str(self.project)!r},"5.9",{scope!r},[{asset!r}])
"""
        self._python(check)
        data = self.read(asset, graph)
        expected = asset + "." + asset.rsplit("/", 1)[1]
        require(data.get("asset_revision_path") == expected, "Unexpected Kismet asset")
        require(
            data.get("asset_revision") == revision,
            "Stale revision. Read the graph again.",
        )
        self._python(check)
        result = self._blueprint(
            "edit_blueprint",
            blueprint=asset,
            graph=graph,
            expected_revision=revision,
            atomic=True,
            operations=[
                {"action": "set_pin_default", "node": node, "pin": pin, "value": value}
            ],
        )
        outcome = result["outcome"]
        require(
            outcome.get("package") == asset
            and outcome.get("compile_status") == "succeeded"
            and outcome.get("save_status") == "saved"
            and outcome.get("applied_in_memory")
            and not outcome.get("save_included_preexisting_changes"),
            "Check package on disk before further changes",
        )
        after = self.read(asset, graph)
        require(
            after.get("asset_revision_path") == expected
            and after.get("asset_revision")
            and after["asset_revision"] != revision
            and not self.status()["dirty"],
            "Verify saved graph and revision manually",
        )
        return {"outcome": outcome, "after": after}

    def _wait(self, level, active, timeout, last=None):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                state = self.status()
            except RuntimeError as err:
                if "running a slow task" not in str(err):
                    raise
            else:
                require(state["level"] in (None, level), "Unexpected map")
                if active and state["playing"] and state["world"]:
                    if last is None:
                        return state
                    require(
                        last["world"] == state["world"],
                        "Unexpected change of Play world",
                    )
                    if state["seconds"] > last["seconds"]:
                        return state
                if (
                    not active
                    and state["level"] == level
                    and not state["playing"]
                    and not state["world"]
                ):
                    return state
            time.sleep(0.15)
        raise TimeoutError("Play state not confirmed. Inspect status before repeating.")

    def cycle(self, level, *, backend="epic", action=None, timeout=45):
        """Only stop the session this call started. Optional action(editor,state)."""
        require(
            backend in ("epic", "pin") and math.isfinite(timeout) and timeout > 0,
            "Invalid Play parameters",
        )
        before = self.status()
        require(
            level == before["level"]
            and not before["world"]
            and not before["playing"]
            and not before["dirty"],
            "Wrong map, existing Play or unsaved assets",
        )
        if backend == "pin":
            require(self.pin("editor.pie_status")["count"] == 0, "Play already active")
            started = self.pin("editor.play")
            require(
                started["pieActive"] and not started.get("alreadyPlaying"),
                "Cannot confirm own Play session",
            )
        else:
            self._python(f"""if level!={level!r} or game or lev.is_in_play_in_editor() or dirty():
    raise RuntimeError("Editor state changed")
lev.editor_request_begin_play()""")
        state = self._wait(level, True, timeout)
        try:
            state = self._wait(level, True, timeout, last=state)
            if backend == "pin":
                status = self.pin("editor.pie_status")
                require(
                    status["count"] == 1
                    and status["contexts"][0]["worldPath"] == state["world"]
                    and not started.get("blueprintsWithErrors"),
                    "Unexpected Play context or blueprint errors",
                )
            result = action(self, state) if action else None
        finally:
            now = self.status()
            require(
                now["world"] == state["world"]
                and now["level"] == level
                and now["seconds"] >= state["seconds"],
                "Play changed. Refusing stop",
            )
            if backend == "pin":
                self.pin("editor.stop")
            else:
                self._python(f"""if not game or game.get_path_name()!={state["world"]!r}:
    raise RuntimeError("Play changed")
lev.editor_request_end_play()""")
            after = self._wait(level, False, timeout)
            require(
                after["dirty"] == before["dirty"],
                "Unexpected dirty packages after Play",
            )
        return {"backend": backend, "during": state, "result": result, "after": after}

    def move(self, state, direction):
        """One AddMovementInput on the actual local pawn. No teleport, no key injection."""
        require(
            len(direction) == 3
            and all(math.isfinite(x) and abs(x) <= 1 for x in direction),
            "Invalid direction",
        )
        pawn = state["pawn"]
        require(pawn and self.status()["pawn"] == pawn, "No matching local pawn")

        def location():
            return self.pin(
                "object.call_function", objectPath=pawn, function="K2_GetActorLocation"
            )["returnValue"]

        start = location()
        self.pin(
            "object.call_function",
            objectPath=pawn,
            function="AddMovementInput",
            args={
                "WorldDirection": dict(zip("XYZ", direction)),
                "ScaleValue": 1,
                "bForce": False,
            },
        )
        time.sleep(0.6)
        end = location()
        return {"start": start, "end": end, "distance_cm": math.dist(start, end)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    tr = commands.add_parser(
        "trace", help="Summarize a closed .utrace without an editor"
    )
    tr.add_argument("file", type=Path)
    tr.add_argument("--exe", type=Path, default=BIN / "UnrealInsightsMCP.exe")
    tr.add_argument(
        "--gpu", action="store_true", help="Include whole-recording GPU overview"
    )
    tr.add_argument("--windows", type=Path)
    tr.add_argument("--csv", type=Path)
    tr.add_argument("--budget", type=float, default=1000 / 30)
    tr.add_argument("--tolerance", type=float, default=0.15)
    for name in ("status", "cycle", "pin-status", "read", "set-pin"):
        sub = commands.add_parser(name)
        sub.add_argument("project", type=Path)
        sub.add_argument("--pid", type=int, required=True)
        sub.add_argument("--port", type=int, default=8000)
        if name in ("cycle", "set-pin"):
            sub.add_argument("--level", required=True)
        if name == "cycle":
            sub.add_argument("--backend", choices=("epic", "pin"), default="epic")
            sub.add_argument("--move", type=float, nargs=3, metavar=("X", "Y", "Z"))
        if name in ("read", "set-pin"):
            sub.add_argument("asset")
            sub.add_argument("--graph", required=name == "set-pin")
            sub.add_argument("--kismet-port", type=int, default=8323)
            sub.add_argument("--token-file", type=Path)
        if name == "set-pin":
            for key in ("source", "scope", "revision", "node", "pin", "value"):
                sub.add_argument("--" + key, required=True)
    args = parser.parse_args()
    if args.cmd == "trace":
        return trace(
            args.file,
            exe=args.exe,
            windows=args.windows,
            comparison=args.csv,
            budget=args.budget,
            tolerance=args.tolerance,
            gpu_summary=args.gpu,
        )
    editor = Editor(args.project, args.pid, args.port)
    if args.cmd == "status":
        return editor.status()
    if args.cmd == "cycle":
        require(not args.move or args.backend == "pin", "--move requires --backend pin")
        return editor.cycle(
            args.level,
            backend=args.backend,
            action=(lambda e, s: e.move(s, args.move)) if args.move else None,
        )
    if args.cmd == "pin-status":
        return editor.pin("editor.pie_status")
    editor.kismet(args.kismet_port, args.token_file)
    if args.cmd == "read":
        return editor.read(args.asset, args.graph)
    return editor.set_pin(
        args.asset,
        args.graph,
        args.node,
        args.pin,
        args.value,
        source=args.source,
        scope=args.scope,
        revision=args.revision,
        level=args.level,
    )


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2, allow_nan=False))
    except Exception as exc:  # noqa: BLE001
        print(str(exc)[:650], file=sys.stderr)
        sys.exit(1)
