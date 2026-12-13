"""Validate PCGEx binaries and a graph across two isolated Unreal commandlets."""
import json
from pathlib import Path
import os
import re
import subprocess
import sys
import uuid

root = Path(__file__).resolve().parent
lab = root / "lab"
project = lab / "SeneschalLab.uproject"
plugin = lab / "Plugins/PCGExtendedToolkit"
descriptor = json.loads((plugin / "PCGExtendedToolkit.uplugin").read_bytes())
if descriptor["VersionName"] != "0.79.9" or descriptor["EngineVersion"] != "5.9.0":
    sys.exit("Unexpected PCGEx version")
binaries = plugin / "Binaries/Win64"
manifest = json.loads((binaries / "UnrealEditor.modules").read_bytes())
for module in descriptor["Modules"]:
    dll = binaries / manifest["Modules"][module["Name"]]
    if not dll.stat().st_size:
        sys.exit("Empty binary: " + str(dll))
print("Verified DLLs:", len(descriptor["Modules"]), flush=True)
engine = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Epic Games/UE_5.9/Engine"
exe = engine / "Binaries/Win64/UnrealEditor-Cmd.exe"
token = uuid.uuid4().hex[:12]
asset = lab / "Content/SeneschalLab" / ("PCG_Test_" + token + ".uasset")
for mode in ("create", "reopen"):
    log = lab / f"{token}-{mode}.log"
    print(mode, log, flush=True)
    env = dict(os.environ, SENESCHAL_LAB_RUN=token, SENESCHAL_LAB_MODE=mode)
    command = [exe, project, "-run=pythonscript", "-script="+str(root / "check_pcgex.py"),
               "-EnablePlugins=PythonScriptPlugin", "-unattended", "-NoSound", "-NullRHI",
               "-NoSplash", "-NoP4", "-NoAutoLoadPackages", "-abslog="+str(log)]
    result = subprocess.run(command, env=env, creationflags=subprocess.CREATE_NO_WINDOW,
                            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, timeout=240)
    content = log.read_text(encoding="utf-8-sig", errors="replace")
    loaded = set(re.findall(r"InternalLoadLibrary: '([^']+)'", content))
    missing = {m["Name"] for m in descriptor["Modules"]} - loaded
    if missing:
        sys.exit(f"Module load not confirmed for {sorted(missing)}. Inspect {log}")
    marker = f"PCGEX_CHECK_OK {mode} /Game/SeneschalLab/PCG_Test_{token} nodes=3 links=3 attribute=LabIndex"
    if result.returncode or marker not in content or not asset.is_file() or not asset.stat().st_size:
        sys.exit(f"Failed {mode}, code {result.returncode}. Inspect {log}")
    print(marker, flush=True)
