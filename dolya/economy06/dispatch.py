"""One local job, one Harness session. Run in a prepared directory on Windows."""
import csv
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
                 WORK/'DEEPSEEK_MEMORY.md',ROOT/'probe.mjs',ROOT/'design.mjs',WORK/'lab'/'design.mjs',WORK/'LOCAL.md']:
        if not path.is_file():
            raise FileNotFoundError(path.name)
    for n in ('TASK.md','LOCAL.md','design.mjs'):
        target=WORK/'lab'/n if n=='design.mjs' else WORK/n
        if target.read_bytes()!=(ROOT/n).read_bytes():
            raise ValueError('Input changed: '+n)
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
    for name in ['market.mjs','town.mjs','sim.mjs','test.mjs']:
        p=WORK/'lab'/name
        if not p.is_file() or p.resolve()!=p or p.stat().st_nlink!=1 or p.stat().st_size>180000:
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
    (RUN/'design.mjs').write_bytes((ROOT/'design.mjs').read_bytes())
    # No write, network, subprocess, native addon or worker grants. No inherited keys.
    args=[NODE,'--permission','--allow-fs-read='+str(RUN),'--max-old-space-size=1536','probe.mjs']
    env={k:os.environ[k] for k in ('SystemRoot','WINDIR','TEMP','TMP') if k in os.environ}
    p=sp.run(args,cwd=RUN,env=env,capture_output=True,creationflags=HIDDEN,
             timeout=min(720,remaining(end)))
    if p.returncode:
        raise ValueError(p.stderr.decode('utf-8','replace')[-2400:].replace(str(RUN),'runner'))
    obj=json.loads(p.stdout)
    r=obj
    if len(r['rows'])!=320 or len(obj['tests'])<22:
        raise ValueError('Invalid benchmark totals')
    (OUT/'results.json').write_bytes(p.stdout)
    with (OUT/'bench.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(r['rows'][0]))
        writer.writeheader()
        for row in r['rows']:
            writer.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in row.items()})
    with (OUT/'services.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        fields=list(obj['snapshots'][0][0][0])
        writer.writerow(['tag','seed','month','teams','seekers','residents','service',*fields])
        for row,history,series in zip(obj['rows'],obj['history'],obj['snapshots'],strict=True):
            for month,services in zip(obj['times'],series,strict=True):
                x=history[month-1]
                for name,service in zip(obj['services'],services,strict=True):
                    writer.writerow([row['tag'],row['seed'],month,x['teams'],x['seekers'],x['residents'],name,*[service[k] for k in fields]])
    with (OUT/'goods.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        fields=list(obj['items'][0][0])
        writer.writerow(['tag','seed','good',*fields])
        for row,items in zip(obj['rows'],obj['items'],strict=True):
            for name,record in zip(obj['goodNames'],items,strict=True):
                writer.writerow([row['tag'],row['seed'],name,*[record[k] for k in fields]])
    for name in src:
        (OUT/name).write_bytes((RUN/name).read_bytes())
    return f"PASS: {len(obj['tests'])} tests, {len(r['rows'])} runs, Node {r['node']}\n"+r['summary']


def run_job():
    end=time.monotonic()+14400
    sid=None
    phases=[
      'Фаза 1. Прочти TASK.md, LOCAL.md, lab/design.mjs. Сразу сохрани в lab/market.mjs только функции расчёта выгодности и изменения числа обозов с лагом в 2 месяца. До 80 строк. Не планируй пока все остальные подсистемы. Ответ PART.',
      'Фаза 2. Заверши только lab/market.mjs по разделу Рынок. Пиши по частям. В конце кратко перечисли экспортированные интерфейсы для следующих этапов.',
      'Фаза 3. Реализуй только lab/town.mjs по разделу Город. Совмести с рынком, сохраняй частями. В конце кратко перечисли интерфейсы.',
      'Фаза 4. Реализуй lab/sim.mjs с run(o,p), походами и интеграцией. Сохраняй по частям, не жди завершения всей задачи для первой записи. Сверь совместимость с предыдущими модулями и контрактом. При необходимости поправь их. Тесты в следующей фазе. Ответ PART.'
    ]
    for turn,prompt in enumerate(phases,1):
        status('РАЗРАБОТКА',f'Этап {turn} из 4')
        sid,_=harness(turn,prompt,sid,end)
    prompt='Фаза 5. Заверши lab/test.mjs по TASK.md, 22 или больше осмысленных проверок. Проверь контракты, при необходимости исправь остальные три модуля. Не запускай код. Ответ RUN_TEST.'
    offset=len(phases)
    for attempt in range(1,7):
        status('РАЗРАБОТКА',f'Попытка {attempt} из 6')
        sid,text=harness(attempt+offset,prompt,sid,end)
        (OUT/'last.txt').write_text(text,encoding='utf-8')
        status('ПРОВЕРКА',f'Попытка {attempt} из 6')
        try:
            preflight()
            src=modules()
            msg=probe(src,end)
        except (ValueError,KeyError,TypeError,sp.TimeoutExpired) as e:
            prompt='FAILED. Исправь сам только свои market.mjs, town.mjs, sim.mjs, test.mjs в lab. Сохрани тесты и требования и ответь RUN_TEST. '+str(e)[:2500]
            (OUT/f'check{attempt}.txt').write_text(prompt,encoding='utf-8')
            continue
        (OUT/'verified.txt').write_text(msg,encoding='utf-8')
        status('ОТЧЁТ',msg)
        sid,report=harness(attempt+offset+1,msg+'\nИспытания прошли. Без правок дай отчёт по TASK и заверши REVIEW.',sid,end)
        if modules()!=src or not report.rstrip().endswith('REVIEW'):
            raise RuntimeError('Final review needs inspection. Tested snapshot saved in result.')
        (OUT/'REPORT.md').write_text(report+'\n\n'+msg,encoding='utf-8')
        required = ('устье','отряды','заведения','груз','купцы','ограничения')
        if len(report)<3500 or not all(k in report.lower() for k in required):
            raise RuntimeError('Report requires review. Calculations and answer saved.')
        status('ГОТОВО',msg)
        (OUT/'complete.ok').write_text('PASS',encoding='utf8')
        return
    raise RuntimeError('Six test rounds exhausted. See check6.txt.')


def dispatch():
    preflight()
    if (ROOT/'started.lock').exists():
        return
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
        print('PREFLIGHT OK')
    elif sys.argv[1:]==['--launch']:
        try:
            dispatch()
        except Exception as exc:
            status('ОСТАНОВЛЕНО',str(exc))
            raise
    else:
        raise SystemExit('Specify --check or --launch')
