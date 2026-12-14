"""Reopen an existing test graph in the dedicated UE 5.9 lab. Never save it."""
from pathlib import Path
import json,re,os,subprocess
root=Path('C:/Polyana/Tools/Seneschal')
lab=root/'lab'
project=lab/'SeneschalLab.uproject'
plugin=lab/'Plugins/PCGExtendedToolkit'
descriptor=json.loads((plugin/'PCGExtendedToolkit.uplugin').read_bytes())
if descriptor['VersionName']!='0.79.9' or descriptor['EngineVersion']!='5.9.0':
    raise ValueError('Unexpected PCGEx version')
binaries=plugin/'Binaries/Win64'
manifest=json.loads((binaries/'UnrealEditor.modules').read_bytes())
modules={m['Name'] for m in descriptor['Modules']}
assert len(modules)==40 and all((binaries/manifest['Modules'][m]).stat().st_size for m in modules)
graph=next((lab/'Content/SeneschalLab').glob('PCG_Test_*.uasset'))
token=graph.stem.removeprefix('PCG_Test_')
log=Path(__file__).resolve().parent/'after/lab.log'
if log.exists() or root.resolve()!=root:raise SystemExit('Check paths')
exe=Path.home()/'Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
env=dict(os.environ,SENESCHAL_LAB_RUN=token,SENESCHAL_LAB_MODE='reopen')
subprocess.run([exe,project,'-run=pythonscript','-script='+str(root/'check_pcgex.py'),
                '-EnablePlugins=PythonScriptPlugin','-unattended','-NoSound','-NullRHI',
                '-NoSplash','-NoP4','-NoAutoLoadPackages','-abslog='+str(log)],env=env,
               creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,timeout=240,check=True)
content=log.read_text(encoding='utf-8-sig',errors='replace')
loaded=set(re.findall(r"InternalLoadLibrary: '([^']+)'", content))
assert not modules-loaded and f'PCGEX_CHECK_OK reopen /Game/SeneschalLab/{graph.stem} nodes=3 links=3 attribute=LabIndex' in content
print('PCGEx OK',len(modules),graph.name)
