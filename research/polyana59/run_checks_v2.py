"""UE 5.9 checks. Sequential, no editor UI, no saves. Use a fresh results directory."""
from pathlib import Path
import subprocess,sys,json,os,time
audit=Path(__file__).resolve().parent
root=audit.parent
if root!=Path('C:/Polyana') or root.resolve()!=root:raise SystemExit('Unexpected root')
exe=Path.home()/'Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
if not sys.argv[1].isidentifier(): raise SystemExit('Choose a new report name')
out=audit/'after'/sys.argv[1]
out.mkdir(parents=True,exist_ok=False)
projects=[root/'Unreal/Forest59_1212/Polyana.uproject',*sorted((root/'00/03_Codex/Anna_C1').glob('UE59_*/AnnaC1.uproject'))]
if len(projects)!=8 or set(sys.argv[2:])-{p.parent.name for p in projects}:raise ValueError('Check project list')
for p in projects:
    name=p.parent.name
    if len(sys.argv)>2 and name not in sys.argv[2:]:continue
    if p.resolve()!=p or json.loads(p.read_text(encoding='utf-8-sig'))['EngineAssociation']!='5.9':raise ValueError(p)
    report=out/(name+'.json')
    log=out/(name+'.log')
    print('Starting',name,flush=True)
    t=time.monotonic()
    proc=subprocess.run([exe,p,'-run=pythonscript','-script='+str(audit/'ue_smoke_v2.py'),'-EnablePlugins=PythonScriptPlugin','-unattended','-NoSound','-NullRHI','-NoSplash','-NoP4','-NoAutoLoadPackages','-NoAnalytics','-abslog='+str(log)],env=dict(os.environ,POLYANA_EXPECTED=str(p),POLYANA_REPORT=str(report),PYTHONDONTWRITEBYTECODE='1'),creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,timeout=900)
    data=json.loads(report.read_text(encoding='utf8')) if report.exists() else {}
    print(name,proc.returncode,round(time.monotonic()-t,1),data.get('complete'),len(data.get('missing_hard',{})),data.get('maps'),flush=True)
    if proc.returncode or not data.get('complete') or 'POLYANA_CHECK_COMPLETE' not in log.read_text(encoding='utf-8-sig',errors='replace'):raise SystemExit('Check '+str(log))
