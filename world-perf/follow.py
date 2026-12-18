"""Resume the completed WorldPerf01 session once, with separate measurements."""
import datetime
import json
from pathlib import Path
import runpy
import sys
import time

root = Path(__file__).resolve().parent
out = root/'exposure'
api = runpy.run_path(str(root/'dispatch.py'))
glob = api['probe'].__globals__


def status(state, detail=''):
    p = out/'status.tmp'
    p.write_text(time.strftime('%Y-%m-%d %H:%M:%S')+'  '+state+'\n'+detail[:1500],encoding='utf-8')
    p.replace(out/'STATUS.txt')


def prepare():
    api['preflight']()
    assert (root/'EXPOSURE.md').is_file()
    assert (out/'runner').resolve()==out/'runner' and (out/'runner').is_dir()
    probe=(root/'probe.mjs').read_text(encoding='utf-8')
    extra=(root/'exposure.mjs').read_text(encoding='utf-8')
    probe=probe.replace("  return s;","""  for(const k of ['surfaceRests','exposureTotal'])
    assert.ok(Number.isSafeInteger(s[k])&&s[k]>=0,k);
  if(day>=3650)assert.ok(s.surfaceRests>c.teams,'surface rests');
  return s;""")
    assert probe.count('process.stdout.write')==1 and 'surfaceRests' in probe
    (out/'probe.mjs').write_text(probe.replace('process.stdout.write',extra+'\nprocess.stdout.write'),encoding='utf-8')


def run():
    prepare()
    if '  ГОТОВО' not in (root/'STATUS.txt').read_text(encoding='utf-8').splitlines()[0]:
        raise RuntimeError('Baseline did not finish, no resume')
    baseline=root/'result'
    assert (baseline/'REPORT.md').is_file()
    for name,src in api['modules']().items():
        if src!=(baseline/name).read_text(encoding='utf-8'):
            raise RuntimeError('Changed files, no resume')
    start=datetime.datetime.fromisoformat((root/'started.lock').read_text().strip()).timestamp()
    end=time.monotonic()+start+14400-time.time()
    if api['remaining'](end)<300:
        raise RuntimeError('No time for follow-up')
    ids=set()
    for log in root.glob('turn[1-7].jsonl'):
        with log.open(encoding='utf-8-sig') as f:
            for line in f:
                if line.strip():
                    e=json.loads(line)
                    if e.get('type')=='final':
                        ids.add(e['sessionId'])
    if len(ids)!=1:
        raise RuntimeError('Need one verified baseline session')
    sid=ids.pop()
    prompt=(root/'EXPOSURE.md').read_text(encoding='utf-8')
    glob.update(OUT=out,RUN=out/'runner')
    for i in range(1,5):
        status('ДОРАБОТКА',str(i))
        sid,answer=api['harness'](10+i,prompt,sid,end)
        (out/'last.txt').write_text(answer,encoding='utf-8')
        status('ПРОВЕРКА',str(i))
        try:
            src=api['modules']()
            glob['ROOT']=out
            msg=api['probe'](src,end)
        except (ValueError,TypeError,KeyError,TimeoutError,glob['sp'].TimeoutExpired) as exc:
            prompt='FAILED. Исправь только lab/sim.mjs и lab/test.mjs и ответь RUN_TEST. '+str(exc)[:2400]
            (out/f'check{i}.txt').write_text(prompt,encoding='utf-8')
            continue
        finally:
            glob['ROOT']=root
        (out/'verified.txt').write_text(msg,encoding='utf-8')
        if api['modules']()!=src:
            raise RuntimeError('Changed files')
        status('ГОТОВО',msg)
        return
    raise RuntimeError('Four attempts exhausted')


if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        prepare()
    elif sys.argv[1:]==['--launch']:
        with (out/'started.lock').open('x') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S'))
        try:
            run()
        except Exception as exc:
            status('ОСТАНОВЛЕНО',str(exc))
            raise
    else:
        raise SystemExit('Specify --check or --launch')
