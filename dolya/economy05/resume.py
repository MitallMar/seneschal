"""Single recovery from a verified first-turn output limit, using the original session."""
import json
from pathlib import Path
import runpy
import sys
import time

root = Path(__file__).resolve().parent
job = runpy.run_path(str(root / 'dispatch.py'))
work = job['WORK']
job['preflight']()
events = [json.loads(line) for line in (root/'turn1.jsonl').read_text(encoding='utf-8-sig').splitlines() if line.strip()]
sid = events[0]['sessionId']
if (events[0]['type'] != 'session' or Path(events[0]['cwd']) != work
        or events[-1]['type'] != 'final' or events[-1]['sessionId'] != sid
        or events[-1]['reason']['kind'] != 'max-tokens'
        or any((work/'lab').iterdir()) or any(job['OUT'].iterdir())
        or any(root.glob('turn[2-9]*')) or (root/'resume.lock').exists()
        or not (root/'chain.lock').exists()):
    raise SystemExit('Not a verified empty first attempt')
start = time.mktime(time.strptime((root/'started.lock').read_text(),'%Y-%m-%d %H:%M:%S'))
end = time.monotonic() + 14400 + start - time.time()
job['remaining'](end)
if sys.argv[1:] == ['--check']:
    print('RESUME PREFLIGHT OK')
    sys.exit(0)
if sys.argv[1:] != ['--resume']:
    raise SystemExit('Explicit --resume needed')
with (root/'resume.lock').open('x') as lock:
    lock.write(time.strftime('%Y-%m-%d %H:%M:%S'))
status = job['status']
try:
    status('ПРОДОЛЖЕНИЕ','Та же сессия. Сохранение начальных функций')
    first = ('Продолжаем TASK.md после лимита вывода. Только маленький первый шаг. Сразу запиши в lab/sim.mjs '
             'чистые функции для детерминированной случайности и предела вывоза с учётом лага, маржи, остатка, '
             'вместимости и закрытия дороги. До 60 строк. Только эти функции, без планирования остальной модели, '
             'без запуска. Сразу после сохранения ответь PART. Полная реализация отдельным сообщением.')
    _, text = job['harness'](2,first,sid,end)
    part = work/'lab'/'sim.mjs'
    if (not part.is_file() or part.resolve()!=part or not 0 < part.stat().st_size <= 220000
            or part.stat().st_nlink!=1):
        raise RuntimeError('No valid partial file')
    prompt = ('Теперь заверши исходное задание TASK.md. Сохраняй работу небольшими частями через инструменты, '
              'начиная с первого блока. Не готовь весь код до первой записи. Сначала дополни lab/sim.mjs, '
              'затем создай lab/test.mjs. Не запускай код. Заверши RUN_TEST. Сохрани все требования.\n'
              + (root/'TASK.md').read_text(encoding='utf-8'))
    job['run_job'](sid, prompt, end, 2, 1)
except Exception as exc:
    status('ОСТАНОВЛЕНО',str(exc))
    raise
