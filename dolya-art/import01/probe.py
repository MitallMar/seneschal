"""Offline test for Godot Editor MCP. Uses only a NEW, isolated copy and local asset files."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import time
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HASHES = {
    "diff": "ea48e0e47ad42c8bd312476178b1248ec66f0eb19156a26a1c222f2a40caaf2d",
    "nor_gl": "c6423169583f31715cf0636954bad524e806848a5f2861fcea6794275f726ff0",
    "rough": "9e3d9a2fd75244892e7acb6bab2eaed1279299510a7970672c0ee27ff1c19fea",
    "ao": "be3536db0cf69c950fff97a196310f486cef8b23d16e6eb48743a58fadef0917",
}
PROJECT = """config_version=5
[application]
config/name="DolyaAssetProbe"
run/main_scene="res://probe.tscn"
config/features=PackedStringArray("4.8","Forward Plus")
[display]
window/size/viewport_width=1280
window/size/viewport_height=720
[editor]
run/main_run_args="--audio-driver Dummy"
[rendering]
anti_aliasing/quality/msaa_3d=2
"""
PLUGIN = """
[editor_plugins]
enabled=PackedStringArray("res://addons/godot_mcp/plugin.cfg")
"""

def free_ports():
    sockets = []
    try:
        for i in range(4):
            s = socket.socket()
            sockets.append(s)
            s.bind(("127.0.0.1", 0))
        return [s.getsockname()[1] for s in sockets]
    finally:
        for s in sockets:
            s.close()

def glb_summary(filename):
    data = filename.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20+size])
    prim = [p for m in doc["meshes"] for p in m["primitives"]]
    return dict(surfaces=len(prim), uv0=sum("TEXCOORD_0" in p["attributes"] for p in prim),
                skins=len(doc.get("skins", [])), clips=len(doc.get("animations", [])),
                textures=len(doc.get("textures", [])))

def prepare(opt):
    p = opt.out / "game"
    base = opt.repo / "dolya-3d"
    addon = opt.addon
    if not (addon / "plugin.cfg").is_file():
        raise FileNotFoundError("Pass the installed godot_mcp addon directory")
    opt.out.mkdir(exist_ok=False, parents=True)
    p.mkdir()
    stats = {f.relative_to(base).as_posix(): glb_summary(f) for f in
             sorted([*base.glob("*.glb"), *base.glob("party/*.glb")])}
    (opt.out/"glbs.json").write_text(json.dumps(stats, indent=2))
    for f in ("gate.glb", "gate.glb.import", "slate.tres", "slate.gdshader", "slate.gdshader.uid"):
        shutil.copyfile(base/f, p/f)
    for suffix, digest in HASHES.items():
        src = opt.maps / f"rock_face_03_{suffix}_1k.jpg"
        if hashlib.sha256(src.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{src.name} is not the reference texture")
        shutil.copyfile(src, p/(suffix+".jpg"))
    shutil.copytree(addon, p/"addons"/"godot_mcp")
    (p/"project.godot").write_text(PROJECT, encoding="utf-8")
    (p/"probe.tscn").write_text('[gd_scene format=3]\n[node name="DolyaAssetProbe" type="Node3D"]\n')
    return p

async def run_bridge(opt, project, common, env):
    exe = Path(sys.executable).with_name("godot-editor-mcp.exe")
    params = StdioServerParameters(command=str(exe), args=[], env=env)
    with (opt.out/"mcp.log").open("w",encoding="utf-8") as err, (opt.out/"editor.log").open("wb") as out:
        async with stdio_client(params, errlog=err) as (read,write), ClientSession(read,write) as client:
            await client.initialize()
            async def tool(name, **kwargs):
                reply = await asyncio.wait_for(client.call_tool("godot_"+name,kwargs),timeout=15)
                if reply.is_error:
                    raise RuntimeError(f"{name}: {str(reply.content)[:400]}")
                body = reply.structured_content or json.loads(reply.content[0].text)
                return body.get("result",body) if isinstance(body,dict) else body

            info = await tool("get_server_info")
            sets = await tool("list_toolsets")
            print("MCP", info["version"], "initial", info["bridge"]["connected"], flush=True)
            if info["bridge"]["connected"]:
                raise RuntimeError("Unexpected editor on this isolated bridge")
            for category in ("inspection","asset_import"):
                if not any(t["name"]==category and t["enabled"] for t in sets):
                    await tool("enable_toolset", category=category)
            (project/"project.godot").write_text(PROJECT+PLUGIN,encoding="utf-8")
            proc = subprocess.Popen(common+["--editor","--max-fps","30","--quit-after","480",
                                            "res://probe.tscn"], stdout=out, stderr=subprocess.STDOUT,env=env)
            states = []
            async def ready():
                limit = time.monotonic()+12
                while proc.poll() is None and time.monotonic()<limit:
                    b = (await tool("get_server_info"))["bridge"]
                    state = b.get("editor_status")
                    if not states or states[-1]!=state:
                        states.append(state)
                    if b["connected"] and b.get("project_path"):
                        if b["project_name"]!="DolyaAssetProbe" or Path(b["project_path"]).resolve()!=project:
                            raise RuntimeError("Mismatched project")
                        if b["addon_version"]!=info["version"]:
                            raise RuntimeError("Mismatched server and addon")
                        if state=="ready":
                            return b
                    await asyncio.sleep(.35)
                raise RuntimeError(f"Expected a ready editor, got {states}")
            try:
                b = await ready()
                print("Bridge",b["project_name"],b["addon_version"],states,flush=True)
                project_info = await tool("inspection_get_project_info")
                result = {"server":info["version"], "addon":b["addon_version"], "godot":b["godot_version"],
                          "name":b["project_name"], "states":states, "inspection":bool(project_info)}
                material = project/"from_mcp.tres"
                args = dict(path="res://from_mcp.tres", albedo="res://diff.jpg",
                            normal="res://nor_gl.jpg", roughness="res://rough.jpg", ao="res://ao.jpg")
                op = "asset_import_create_material_from_textures"
                result["preview"] = await tool(op, dry_run=True, **args)
                if material.exists():
                    raise RuntimeError("Material present after dry run")
                await ready()
                result["created"] = await tool(op, **args)
                if not material.is_file():
                    raise RuntimeError("Missing .tres file after material creation")
                (opt.out/"observed.json").write_text(json.dumps(result, indent=2),encoding="utf-8")
                print("Created",result["created"],flush=True)
            finally:
                # The editor exits by itself on the frame limit. Never address a shared editor.
                try:
                    code = await asyncio.to_thread(proc.wait,timeout=32)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=10)
                    raise
                if code:
                    raise RuntimeError(f"Isolated editor exited with code {code}")

def main(opt):
    bridge,debug,dap,lsp = free_ports()
    project=prepare(opt)
    env = {k:v for k,v in os.environ.items() if not k.startswith("GODOT_MCP_")}
    env.update(GODOT_MCP_BRIDGE_URL=f"ws://127.0.0.1:{bridge}", GODOT_MCP_BRIDGE_TOKEN=secrets.token_urlsafe(),
               GODOT_MCP_PROJECT_DIR=str(project), GODOT_MCP_GODOT_BIN=str(opt.godot),
               GODOT_MCP_DEFAULT_TOOLSETS="inspection,asset_import")
    common = [str(opt.godot),"--audio-driver","Dummy","--headless","--path",str(project),
              "--debug-server",f"tcp://127.0.0.1:{debug}","--dap-port",str(dap),"--lsp-port",str(lsp)]
    with (opt.out/"import.log").open("wb") as out:
        subprocess.run(common+["--import"],stdout=out,stderr=subprocess.STDOUT,check=True,timeout=80,env=env)
    try:
        asyncio.run(run_bridge(opt,project,common,env))
    finally:
        (project/"project.godot").write_text(PROJECT,encoding="utf-8")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("repo","out","godot","addon","maps"):
        parser.add_argument("--"+arg,required=True,type=lambda s:Path(s).resolve())
    main(parser.parse_args())
