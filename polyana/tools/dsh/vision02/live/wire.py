"""Loopback-only serialization check. No real API key, callback or inference."""
import base64
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import time

root = Path(os.environ["LOCALAPPDATA"]) / "SeneschalVision121"
assert (root / "stop.request").exists()
work = root / sys.argv[1]
assert work.parent == root and work.name.startswith("loopback")
work.mkdir()
trial = root / "trial"
pair = sys.argv[2] if len(sys.argv)>2 else None
assert pair in (None, "CONTROL", "IMAGE")
fixture = (trial / "sample.png").read_bytes()
expected = json.loads((root / "verifier/expected.json").read_text())
profile = Path.home() / ".dsh/profiles/seneschal-vision121"
cli = json.loads((root / "settings.json").read_text(encoding="utf-8-sig"))["cli"]
state = work / "state"
env = dict(os.environ, CODEX_DSH_BRIDGE_STATE=str(state), LAB_NO_AUTH="loopback-only")
env.pop("HF_MODELRUN_API_KEY", None)
flags = dict(cwd=work, env=env, creationflags=sp.CREATE_NO_WINDOW)


class Inspector(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        assert 0 < length < 1_000_000 and self.path == "/v1/chat/completions"
        request = json.loads(self.rfile.read(length))
        parts = [p for m in request["messages"] if isinstance(m["content"], list) for p in m["content"]]
        images = [p["image_url"]["url"] for p in parts if p["type"] == "image_url"]
        assert len(images) == (0 if pair=="CONTROL" else 1)
        if pair:
            assert len(parts)==2 and "PAIR_TRIAL_V1" not in json.dumps(request)
            assert request["max_completion_tokens"]==65536
        prefix, encoded = images[0].split(",", 1) if images else ("none","")
        data = base64.b64decode(encoded, validate=True)
        text = json.dumps(request).replace(encoded, "") if encoded else json.dumps(request)
        report = dict(roles=[m["role"] for m in request["messages"]],
                      blocks=[p["type"] for p in parts], mime=prefix,
                      sha256=hashlib.sha256(data).hexdigest(), identical=data == fixture,
                      leaked=expected["code"] in text, fields=sorted(request),
                      tools=len(request.get("tools", [])))
        (work / "shape.json").write_text(json.dumps(report))
        self.send_error(400, "Deliberate end of loopback test")


with http.server.HTTPServer(("127.0.0.1", 0), Inspector) as server:
    url = f"http://127.0.0.1:{server.server_port}/v1"
    patch = (profile / "cordis.patch.yml").read_text(encoding="utf-8-sig")
    patch = patch.replace("https://router.huggingface.co/v1", url).replace("HF_MODELRUN_API_KEY", "LAB_NO_AUTH")
    patch += "\n- id: codex-dsh-bridge\n  name: '@local/codex-dsh-bridge'\n  config:\n    stateDir: " + json.dumps(str(state)) + "\n"
    (work / "local.yml").write_text(patch, encoding="utf-8")
    args = [cli, "--profile", "seneschal-vision121", "--patch", "local.yml"]
    dump = sp.check_output(args + ["--dump-config"], **flags).decode("utf-8")
    assert url in dump and "router.huggingface.co" not in dump and "apiKeyEnv: LAB_NO_AUTH" in dump
    assert "allow: []" in dump
    with (work / "host.err").open("wb") as err:
        host = sp.Popen(args + ["--no-open", "--host", "127.0.0.1", "--port", "0"],
                        stdout=sp.DEVNULL, stderr=err, **flags)
        try:
            for _ in range(100):
                if (state / "health.json").exists():
                    if json.loads((state / "health.json").read_text())["capabilities"]["vision"]["supported"]:
                        break
                assert host.poll() is None
                time.sleep(.2)
            else:
                raise TimeoutError("local host")
            task = ["-Task", "PAIR_TRIAL_V1_"+pair] if pair else ["-TaskFile", trial / "visual.txt"]
            limits = Path(__file__).with_name("investigation.json").resolve() if pair else trial / "limits.json"
            image = [] if pair=="CONTROL" else ["-Vision", "-InputFile", trial / "sample.png"]
            output = sp.check_output(["powershell.exe", "-NoProfile", "-File", root / "dsh-bridge.ps1",
                "submit", "-StateDir", state, "-Key", "offline-wire", "-Executor", "dsh",
                "-ResultDir", work / "result", *task, "-ConstraintsFile", limits, *image], **flags)
            job = json.loads(output)["job_id"]
            result = state / "jobs" / job / "result.json"
            server.timeout = .5
            for _ in range(60):
                if result.exists():
                    break
                server.handle_request()
            print((work / "shape.json").read_text())
            assert result.exists()
        finally:
            if host.poll() is None:
                sp.run(["taskkill.exe", "/PID", str(host.pid), "/T", "/F"], stdout=sp.DEVNULL, **flags)
                host.wait(timeout=10)
