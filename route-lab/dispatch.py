"""One local job, one Harness session. Run in a prepared directory on Windows."""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

ROOT = Path(__file__).resolve().parent
WORK = Path((ROOT/'worker.txt').read_text(encoding='utf-8-sig').strip())
RUN = ROOT / 'runner'
OUT = ROOT / 'result'
CLI = Path(os.environ['LOCALAPPDATA'])/'Programs/DeepSeek Harness/resources/runtime/cli/bin/dsh.cmd'
NODE = Path('C:/Program Files/nodejs/node.exe')
HIDDEN = sp.CREATE_NO_WINDOW


def status(state, detail=''):
    p = ROOT/'status.tmp'
    p.write_text(time.strftime('%Y-%m-%d %H:%M:%S')+'  '+state+'\n'+detail[:1100]+'\n',encoding='utf-8')
    p.replace(ROOT/'STATUS.txt')


def preflight():
    for path in [CLI,NODE,ROOT/'sail.yml',ROOT/'TASK.md',WORK/'AGENTS.md',
                 WORK/'DEEPSEEK_MEMORY.md',ROOT/'smoke.mjs']:
        if not path.is_file():
            raise FileNotFoundError(path.name)
    if any(c in str(ROOT)+str(CLI) for c in '%!&|^"'):
        raise ValueError('unsupported path')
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
    for name in ['solver.mjs','test.mjs']:
        p=WORK/'lab'/name
        if not p.is_file() or p.resolve()!=p or p.stat().st_nlink!=1 or p.stat().st_size>140000:
            raise ValueError('Invalid or missing '+name)
        source=p.read_text(encoding='utf-8-sig')
        if re.search(r'\b(process|require|eval|Function|WebAssembly|globalThis|fetch|Worker|XMLHttpRequest)\b|\bimport\s*\(|node:',source):
            raise ValueError('Use pure computation only in '+name+' (also check comments).')
        found[name]=source
    return found

def check(stage,end):
    src=modules()
    for name,s in src.items():
        (RUN/name).write_text(s,encoding='utf-8')
    for name in ['smoke.mjs','probe.mjs','cases.mjs','oracle.mjs','clearance.mjs','finish.mjs']:
        if (ROOT/name).is_file():
            (RUN/name).write_bytes((ROOT/name).read_bytes())
    args=[NODE,'--permission','--allow-fs-read='+str(RUN),'--max-old-space-size=1536']
    if stage in ('smoke','revision'):
        args+=['--input-type=module','-e',"""import {compile} from './solver.mjs';
import {selfTest} from './test.mjs';import {smoke} from './smoke.mjs';
smoke(compile);const t=selfTest();
if(!Array.isArray(t)||new Set(t).size<12)throw Error('12 tests required');
console.log(JSON.stringify({tests:t}));"""]
    else:
        args+=['probe.mjs']
    env={k:os.environ[k] for k in ('SystemRoot','WINDIR','TEMP','TMP') if k in os.environ}
    p=sp.run(args,cwd=RUN,env=env,capture_output=True,creationflags=HIDDEN,
             timeout=min(120,remaining(end)))
    if p.returncode:
        raise ValueError(p.stderr.decode('utf-8','replace')[-2000:].replace(str(RUN),'runner'))
    obj=json.loads(p.stdout)
    if stage in ('full','review') and not obj.get('passed'):
        raise ValueError(str(obj)[:1000])
    (OUT/(stage+'.json')).write_bytes(p.stdout)
    for name,data in src.items():
        (OUT/name).write_text(data,encoding='utf-8')
    return len(obj.get('tests',[]))


def run(action):
    preflight()
    first=ROOT/'started.lock'
    if action=='start':
        first.open('x').close()
        turn,sid=0,None
        prompt=(ROOT/'TASK.md').read_text(encoding='utf-8')
        stage='smoke'
    elif action=='revise':
        turn,sid=json.loads((ROOT/'state.json').read_text())
        if turn!=1 or not (OUT/'complete.ok').is_file():
            raise RuntimeError('Unexpected baseline')
        (ROOT/'revision.lock').open('x').close()
        prompt=(ROOT/'REVISION.md').read_text(encoding='utf-8')
        stage='revision'
    elif action=='review':
        turn,sid=json.loads((ROOT/'state.json').read_text())
        if turn<2 or not (OUT/'revision.json').is_file() or (OUT/'review.ok').exists():
            raise RuntimeError('Unexpected review state')
        prompt=None
        stage='review'
    elif action=='full':
        turn,sid=json.loads((ROOT/'state.json').read_text())
        if not (OUT/'smoke.json').is_file() or (OUT/'complete.ok').exists():
            raise RuntimeError('No pending review')
        prompt=None
        stage='full'
    else:
        raise ValueError('Use start or full')
    end=time.monotonic()+max(0,1800-(time.time()-first.stat().st_mtime))
    while True:
        if prompt:
            if turn>=4:
                raise RuntimeError('Attempt limit reached')
            turn+=1
            status('SAIL '+str(turn))
            sid,answer=harness(turn,prompt,sid,end)
            (ROOT/'state.json').write_text(json.dumps([turn,sid]))
            (OUT/f'answer{turn}.md').write_text(answer,encoding='utf-8')
        status('CHECK '+stage)
        try:
            tests=check(stage,end)
        except (ValueError,TypeError,KeyError,sp.TimeoutExpired) as exc:
            prompt='FAILED. Исправь только lab/solver.mjs и lab/test.mjs. Повтори отчёт и RUN_TEST. '+str(exc)[:2100]
            (OUT/f'check{turn}.txt').write_text(prompt,encoding='utf-8')
            continue
        if stage=='review':
            (OUT/'review.ok').write_text('PASS')
        if stage=='full':
            (OUT/'complete.ok').write_text('PASS')
        status('PASS '+stage,f'attempt {turn}, tests {tests}')
        print('PASS',stage,turn,tests)
        return


if __name__=='__main__':
    try:
        run(sys.argv[1])
    except Exception as error:
        status('STOP',str(error))
        raise
