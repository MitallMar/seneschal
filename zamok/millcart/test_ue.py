"""Verify the static FBX in two isolated UE 5.9 commandlets. Windows."""
import subprocess as sp,sys,uuid,os,json,shutil
from pathlib import Path
base=Path('C:/Polyana/Tools/Seneschal')
src=base/'lab/SeneschalLab.uproject'
root=base/('MillTrial_'+uuid.uuid4().hex[:10])
root.mkdir();(root/'Content').mkdir();(root/'Config').mkdir()
print(root,flush=True)
desc=json.loads(src.read_bytes());assert desc['EngineAssociation']=='5.9'
desc['Plugins']=[dict(Name='PythonScriptPlugin',Enabled=True)]
project=root/'MillProbe.uproject';project.write_text(json.dumps(desc))
exe=Path.home()/'Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
script=root/'check.py'
shutil.copyfile(Path(__file__).with_name('unreal_check.py'),script)
shutil.copyfile(Path(sys.argv[1])/'SM_MillCart.fbx',root/'SM_MillCart.fbx')
guard=Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'
for mode in ('create','reopen'):
    log=root/(mode+'.log')
    env=dict(os.environ,MILL_TEST=str(root),MILL_SOURCE=str(src),MILL_MODE=mode,MILL_GUARD=str(guard))
    r=sp.run([exe,project,'-run=pythonscript','-script='+str(script),'-unattended','-nosound','-nullrhi',
              '-nosplash','-nop4','-NoAutoLoadPackages','-abslog='+str(log)],env=env,timeout=240,
             creationflags=sp.CREATE_NO_WINDOW,stdout=sp.DEVNULL,stderr=sp.STDOUT)
    txt=log.read_text(encoding='utf-8-sig',errors='replace')
    if r.returncode or 'MILL_GOOD '+root.name+' '+mode not in txt:
        print('\n'.join(l for l in txt.splitlines() if 'Error:' in l or 'IMPORTED' in l)[-1800:])
        sys.exit(1)
    report=json.loads((root/(mode+'.json')).read_text())
    print(mode,report)
    if mode=='create':first=report
    else:assert first==report
assert (root/'Content/Trial/SM_MillCart.uasset').stat().st_size>10000
