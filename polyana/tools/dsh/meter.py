"""Local DSH v4 collector. Only read registered project logs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
from datetime import datetime, timezone

from meter_core import Meter, cost_nano

HOME = Path('C:/Polyana/Tools/Seneschal/DeepSeek/stats')
ROOT = Path.home()/'.dsh/sessions'
HERE = Path(__file__).resolve().parent
NODE = (HERE/'node.txt').read_text().strip() if (HERE/'node.txt').exists() else 'node'
HF = 'deepseek-ai/DeepSeek-V4.1-Flash-1214:'
ROUTES = {('hf-sail', HF+'sail-research'): 'Sail',
          ('hf-modelrun', HF+'modelrun'): 'ModelRun',
          ('deepseek-official', 'deepseek-flash'): 'DeepSeek'}
RATES = {'Sail': (90, .6, 300), 'ModelRun': (35, 1, 220),
         'DeepSeek': (150, 3, 600)}
FIELDS = 'steps fresh cached output unknown total ms nano'.split()


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def folder(path):
    return '--'+re.sub(r'[^a-zA-Z0-9]+', '-', str(Path(path).resolve())).strip('-')+'--'


def rate(route, stamp):
    t = datetime.fromtimestamp(stamp/1000, timezone.utc)
    if route == 'DeepSeek' and t.weekday() < 5 and (1 <= t.hour < 4 or 6 <= t.hour < 10):
        return (300, 6, 1200)
    return RATES.get(route)


def account(events):
    turns = {}
    for e in events:
        n = e['turn']
        t = turns.setdefault(n, dict(start=e['time'], steps={}, status='incomplete'))
        t['end'] = e['time']
        kind = e['type']
        if kind == 'turn/end':
            t['status'] = 'completed' if e['completed'] else 'failed'
        if kind in ('assistant/message', 'step/end'):
            if kind == 'assistant/message' or e['step'] not in t['steps']:
                t['steps'][e['step']] = e
    result = []
    for n, t in turns.items():
        m = Meter()
        routes = set()
        nano = 0
        prices = {}
        for step, e in t['steps'].items():
            route = ROUTES.get((e.get('provider'), e.get('model')), '?')
            routes.add(route)
            rates = rate(route, e['time'])
            event = dict(type='status', phase='step_end', turn=n, step=step, usage=e.get('usage'))
            m.feed(event)
            if rates:
                one = Meter()
                one.feed(event)
                nano += cost_nano(one.finish(), rates)
                prices[route+str(rates)] = rates
        row = m.finish()
        row.update(turn=n, start=t['start'], ms=max(0, t['end']-t['start']),
                   status=t['status'], route='+'.join(sorted(routes)) or '?',
                   nano=nano, prices=prices,
                   partial=bool(row['partial'] or row['unknown'] or '?' in routes
                                or not routes or t['status'] != 'completed'))
        result.append(row)
    return result


def group(records):
    groups = {}
    for sid, label, thread, data in records:
        labels = json.loads(label)
        for t in json.loads(data):
            first = max(k for k in map(int, labels) if k <= t['turn'])
            key = (sid, first)
            if key not in groups:
                groups[key] = dict(name=labels[str(first)], thread=thread, id=sid[:7],
                                   start=t['start'], runs=0, partial=False, routes=set(),
                                   **dict.fromkeys(FIELDS, 0))
            g = groups[key]
            g['runs'] += 1
            g['routes'].add(t['route'])
            g['partial'] |= t['partial']
            g['status'] = t['status']
            for field in FIELDS:
                g[field] += t[field]
    for g in groups.values():
        g['route'] = ' / '.join(sorted(g.pop('routes')))
        g['when'] = datetime.fromtimestamp(g['start']/1000).strftime('%Y-%m-%d %H:%M')
    return sorted(groups.values(), key=lambda g: -g['start'])


def sync(db):
    roots = {k.lower():(label,thread) for k,label,thread in db.execute('select * from scope')}
    files = dict(db.execute('select id,stamp from sessions'))
    errors = 0
    for directory in ROOT.iterdir():
        name = directory.name.lower()
        info = roots.get(name)
        if not info:
            if '-temp-seneschal-dsh-' in name:
                title = 'Запуск Сенешаля'
            elif name.startswith(('--c-polyana-dolya-qa-', '--c-polyana-tools-seneschal-deepseek-')):
                title = directory.name.rstrip('-').removesuffix('-worker').split('-')[-1]
            else:
                continue
            info = json.dumps({1:title}), '—'
        for f in directory.glob('*/session.v4.jsonl.zstd'):
            sid = digest(f.parent.name)
            try:
                st = f.stat()
                stamp = f'{st.st_size}/{st.st_mtime_ns}'
                if files.get(sid) == stamp:
                    continue
                raw = subprocess.check_output([NODE, HERE/'read-session.cjs', f],
                                              stderr=subprocess.DEVNULL, timeout=30)
                rows = account(map(json.loads, raw.splitlines()))
                if not rows or st.st_mtime_ns != f.stat().st_mtime_ns:
                    errors += 1
                    continue
                db.execute('insert or replace into sessions values(?,?,?,?,?)',
                           (sid, stamp, *info, json.dumps(rows)))
            except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
                errors += 1
    tasks = group(db.execute('select id,label,thread,data from sessions'))
    payload = json.dumps(tasks, ensure_ascii=False).replace('<', r'\u003c')
    html = (HERE/'report.html').read_text('utf8').replace('@@ERRORS@@',str(errors))
    html = html.replace('@@TIME@@',datetime.now().strftime('%d.%m.%Y %H:%M')).replace('@@DATA@@',payload)
    tmp = HOME/'index.new'
    tmp.write_text(html, encoding='utf8')
    tmp.replace(HOME/'index.html')
    print(len(tasks), 'tasks,', errors, 'pending')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['sync','register'])
    parser.add_argument('path', nargs='?')
    parser.add_argument('title', nargs='?')
    parser.add_argument('--key', action='store_true')
    parser.add_argument('--split', type=int)
    parser.add_argument('--second')
    args = parser.parse_args()
    HOME.mkdir(exist_ok=True, parents=True)
    with sqlite3.connect(HOME/'meter.sqlite', timeout=60) as db:
        db.execute('begin immediate')
        db.execute('create table if not exists scope(folder text primary key,label text,thread text)')
        db.execute('create table if not exists sessions(id text primary key,stamp text,label text,thread text,data text)')
        if args.action == 'register':
            path = args.path if args.key else folder(args.path)
            labels = {1:(args.title or Path(args.path).name)[:100]}
            if args.split and args.second:
                labels[args.split] = args.second[:100]
            thread = os.environ.get('CODEX_THREAD_ID')
            tag = digest(thread)[:8] if thread else '—'
            db.execute('insert or replace into scope values(?,?,?)',
                       (path.lower(),json.dumps(labels),tag))
        else:
            sync(db)


if __name__ == '__main__':
    main()
