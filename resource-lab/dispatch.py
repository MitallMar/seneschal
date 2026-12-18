"""One local job, one Harness session. Run in a prepared directory on Windows."""
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

ROOT = Path(__file__).resolve().parent
WORK = ROOT / 'worker'
RUN = ROOT / 'runner'
OUT = ROOT / 'result'
CLI = Path(os.environ['LOCALAPPDATA'])/'Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd'
NODE = Path('C:/Program Files/nodejs/node.exe')
MAP_SHA = '7577a1aff7e51317981e19ddca90022d8529cf5cb2f35b906c865171153ef5a5'
HIDDEN = sp.CREATE_NO_WINDOW


def status(state, detail=''):
    p = ROOT/'status.tmp'
    p.write_text(time.strftime('%Y-%m-%d %H:%M:%S')+'  '+state+'\n'+detail[:1500]+'\n',encoding='utf-8')
    p.replace(ROOT/'STATUS.txt')


def busy():
    # Match the predecessor's private launch profile, including resumed attempts.
    cmd = r"""$ErrorActionPreference='Stop'
$jobs=Get-CimInstance Win32_Process -Filter "Name='DeepSeek Harness.exe'"
if ($jobs | Where-Object { $_.CommandLine -match 'Seneschal[\\/]DeepSeek[\\/]bridge12[\\/]sail\.yml' }) {exit 5}
exit 0"""
    rc = sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],
                capture_output=True,creationflags=HIDDEN,timeout=45).returncode
    if rc not in (0,5):
        raise RuntimeError('Cannot check bridge12')
    return rc == 5


def preflight():
    for path in [CLI,NODE,ROOT/'sail.yml',ROOT/'TASK.md',WORK/'AGENTS.md',
                 WORK/'DEEPSEEK_MEMORY.md',ROOT/'probe.mjs']:
        if not path.is_file():
            raise FileNotFoundError(path.name)
    if any(c in str(ROOT)+str(CLI) for c in '%!&|^"'):
        raise ValueError('unsupported path')
    for path in [WORK/'reference/layer.json', RUN/'layer.json']:
        if hashlib.sha256(path.read_bytes()).hexdigest()!=MAP_SHA:
            raise RuntimeError('Wrong first layer')
    for path in [WORK,WORK/'lab',OUT,RUN]:
        if not path.is_dir() or path.resolve()!=path:
            raise ValueError('Invalid directory '+path.name)


def remaining(end):
    left = end-time.monotonic()
    if left < 1:
        raise TimeoutError('Job deadline')
    return left


def harness(turn, prompt, sid, end):
    if sid and not re.fullmatch(r'session-[0-9a-f-]+',sid):
        raise ValueError('Invalid session')
    resume = ' --session-id '+sid if sid else ''
    cmd = f'call "{CLI}" headless --patch "{ROOT/"sail.yml"}" --json --permission-mode workspace-write --approval-policy never{resume} -'
    env = os.environ.copy()
    for key in ('HF_MODELRUN_API_KEY','DEEPSEEK_API_KEY','HF_TOKEN','DSH_SESSION_ID'):
        env.pop(key,None)
    log = ROOT/f'turn{turn}.jsonl'
    with log.open('xb') as stdout, log.with_suffix('.err').open('xb') as stderr:
        timeout=remaining(end)
        p=sp.Popen(cmd,shell=True,cwd=WORK,creationflags=HIDDEN,env=env,
                   stdin=sp.PIPE,stdout=stdout,stderr=stderr)
        try:
            p.communicate(prompt.encode('utf-8'),timeout=timeout)
        except sp.TimeoutExpired:
            if p.poll() is None:
                sp.run(['taskkill','/PID',str(p.pid),'/T','/F'],capture_output=True,creationflags=HIDDEN)
            raise TimeoutError('Harness deadline')
    final=None
    with log.open(encoding='utf-8-sig') as f:
        for line in f:
            if line.strip():
                event=json.loads(line)
                if event.get('type')=='final':
                    final=event
    if p.returncode or not final or final.get('reason',{}).get('kind')!='completed':
        raise RuntimeError(f'Harness turn {turn} incomplete. Check status before any retry.')
    if sid and sid!=final['sessionId']:
        raise RuntimeError('Changed session')
    return final['sessionId'],final['text']


def modules():
    found={}
    for name in ['sim.mjs','test.mjs']:
        p=WORK/'lab'/name
        if not p.is_file() or p.resolve()!=p or p.stat().st_nlink!=1 or p.stat().st_size>220000:
            raise ValueError('Invalid or missing '+name)
        source=p.read_text(encoding='utf-8-sig')
        if re.search(r'\b(process|require|eval|Function|WebAssembly|globalThis|fetch|Worker|XMLHttpRequest)\b|\bimport\s*\(|node:',source):
            raise ValueError('Use pure computation only in '+name+' (also check comments).')
        found[name]=source
    return found


def probe(src, end):
    for name,source in src.items():
        (RUN/name).write_text(source,encoding='utf-8')
    (RUN/'probe.mjs').write_bytes((ROOT/'probe.mjs').read_bytes())
    # No write, network, subprocess, native addon or worker grants. No inherited keys.
    args=[NODE,'--permission','--allow-fs-read='+str(RUN),'--max-old-space-size=1536','probe.mjs']
    env={k:os.environ[k] for k in ('SystemRoot','WINDIR','TEMP','TMP') if k in os.environ}
    p=sp.run(args,cwd=RUN,env=env,capture_output=True,creationflags=HIDDEN,
             timeout=min(600,remaining(end)))
    if p.returncode:
        raise ValueError(p.stderr.decode('utf-8','replace')[:2400].replace(str(RUN),'runner'))
    obj=json.loads(p.stdout)
    r=obj['result']
    if r['map_id']!='4dbb4b8c95a71d69' or r['histories']<20000 or len(obj['tests'])<8:
        raise ValueError('Invalid simulation totals')
    (OUT/'results.json').write_bytes(p.stdout)
    with (OUT/'scenarios.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(r['rows'][0]))
        writer.writeheader()
        for row in r['rows']:
            writer.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in row.items()})
    (OUT/'charts.txt').write_text(r['chart'],encoding='utf-8')
    for name in src:
        (OUT/name).write_bytes((RUN/name).read_bytes())
    msg=f"PASS: {len(obj['tests'])} tests, {r['histories']} histories, {r['trips']} trips, {len(r['rows'])} rows.\n"
    return msg+r['summary']+'\n'+r['chart']


def run_job():
    end=time.monotonic()+7200
    prompt=(ROOT/'TASK.md').read_text(encoding='utf-8')
    sid=None
    for attempt in range(1,5):
        status('РАЗРАБОТКА',f'Попытка {attempt} из 4')
        sid,text=harness(attempt,prompt,sid,end)
        (OUT/'last.txt').write_text(text,encoding='utf-8')
        status('ПРОВЕРКА',f'Попытка {attempt} из 4')
        try:
            src=modules()
            msg=probe(src,end)
        except (ValueError,KeyError,TypeError,sp.TimeoutExpired) as e:
            prompt='FAILED. Исправь сам только lab/sim.mjs и lab/test.mjs и ответь RUN_TEST. '+str(e)[:2500]
            (OUT/f'check{attempt}.txt').write_text(prompt,encoding='utf-8')
            continue
        (OUT/'verified.txt').write_text(msg,encoding='utf-8')
        status('ОТЧЁТ',msg)
        sid,report=harness(attempt+1,msg+'\nИспытания прошли. Без правок дай отчёт по TASK и заверши REVIEW.',sid,end)
        if modules()!=src or not report.rstrip().endswith('REVIEW'):
            raise RuntimeError('Final review needs inspection. Tested snapshot saved in result.')
        (OUT/'REPORT.md').write_text(report+'\n\n'+msg,encoding='utf-8')
        status('ГОТОВО',msg)
        return
    raise RuntimeError('Four test rounds exhausted. See check4.txt.')


def dispatch():
    preflight()
    if (ROOT/'started.lock').exists():
        return
    until=time.monotonic()+3600
    while busy():
        status('ОЖИДАНИЕ','Ещё работает Bridge 1.2')
        if time.monotonic()>=until:
            raise TimeoutError('Bridge still active after one extra hour. No new call.')
        time.sleep(60)
    # A previous interrupted paid invocation must never be resubmitted blindly.
    try:
        with (ROOT/'started.lock').open('x') as lock:
            lock.write(time.strftime('%Y-%m-%d %H:%M:%S'))
    except FileExistsError:
        return
    run_job()


if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        preflight()
        print('PREFLIGHT OK; bridge active:',busy())
    elif sys.argv[1:]==['--launch']:
        try:
            dispatch()
        except Exception as exc:
            status('ОСТАНОВЛЕНО',str(exc))
            raise
    else:
        raise SystemExit('Specify --check or --launch')
