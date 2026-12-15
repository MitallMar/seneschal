"""Run from the repository root with Windows Python 3.12 and PowerShell 7."""
from contextlib import contextmanager
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = Path('outputs/baku-orc/v08-1512').resolve()
LANE = ROOT / 'background'
BASE = LANE / 'base.blend'
SHA = 'ad59d83ae2a51e3236255bdaf736bd74ba1c20dc3540193053ef915d80b5801b'
SNAP = Path.home() / '.codex/skills/character-experiment/scripts/snapshot.py'
BLENDER = Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
PATHS = Path('C:/Polyana/Tools/Seneschal/blend_paths.py')
CMD = [BLENDER, '--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1']


def verify(out, phase):
    with (out / f'{phase}.log').open('xb') as log:
        for mode, directory, manifest in [
            ('copy', LANE, 'common-manifest.json'),
            ('verify', ROOT / 'common', 'common-manifest.json'),
            ('verify', Path('Ork/Fusion_02'), 'source.json'),
        ]:
            sp.run([sys.executable, '-I', '-B', '-X', 'utf8', SNAP, mode, directory, ROOT / manifest],
                   check=True, stdout=log)
        with BASE.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        assert digest == SHA
        log.write(digest.encode())


@contextmanager
def sampler(pid, directory):
    directory.mkdir()
    with (directory / 'sampler.log').open('xb') as log:
        proc = sp.Popen(['pwsh', '-NoProfile', '-File', HERE / 'monitor.ps1', str(pid), directory],
                        stdout=log, stderr=sp.STDOUT, creationflags=sp.CREATE_NO_WINDOW)
        try:
            until = time.monotonic() + 30
            path = directory / 'memory.csv'
            while not (path.exists() and path.stat().st_size > 60):
                if proc.poll() is not None or time.monotonic() > until:
                    raise RuntimeError(f'Sampler failed, see {log.name}')
                time.sleep(.05)
            yield
        finally:
            (directory / 'end').touch()
            if proc.wait(timeout=30):
                raise RuntimeError(f'Sampler failed, see {log.name}')


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def run_series(out, env, log, debug, times):
    def receive():
        while line := proc.stdout.readline():
            log.write(line)
            if line.startswith(b'ORC_REPLY '):
                return json.loads(line[10:])
        raise RuntimeError(f'No reply, see {log.name} and {debug.name}')

    def record(data, start, response):
        elapsed = (time.perf_counter_ns() - start) / 1e6
        row = dict(**data, ms=elapsed, **response)
        print(json.dumps(row), file=times, flush=True)
        print(data, round(elapsed, 2), flush=True)
        return row.get('result')

    def request(op, dev='', stage='', **extra):
        data = dict(op=op, dev=dev, stage=stage, **extra)
        start = time.perf_counter_ns()
        proc.stdin.write(json.dumps(data).encode() + b'\n')
        proc.stdin.flush()
        return record(data, start, receive())

    args = CMD + ['--debug-cycles', '--python', HERE / 'worker.py', '--', out]
    start = time.perf_counter_ns()
    proc = sp.Popen(args, stdin=sp.PIPE, stdout=sp.PIPE, stderr=debug, env=env)
    try:
        record(dict(op='ready', pid=proc.pid), start, receive())
        request('open')
        for dev in ('CPU', 'GPU'):
            if dev == 'GPU':
                request('gpu', dev)
            request('warm', dev, 'warm')
            with sampler(proc.pid, out / dev):
                initial = request('check', dev, 'A')
                assert not initial['moved']
                a = read(out / f'{dev}_A-live.json')
                assert not a['modifiers'] and a == read(out / 'CPU_A-live.json')
                request('render', dev, 'A')
                request('render', dev, 'A2')
                request('save', dev, 'A')
                for i in ('', '1', '2', '3'):
                    b, r = 'B' + i, 'R' + i
                    request('edit', dev, b, height=initial['height'])
                    delta = request('check', dev, b)
                    assert delta['moved'] == 27541
                    assert read(out / f'{dev}_{b}-live.json') == read(out / 'CPU_B-live.json')
                    request('render', dev, b)
                    if not i:
                        request('save', dev, b)
                    request('rollback', dev, r)
                    assert request('check', dev, r) == initial
                    assert read(out / f'{dev}_{r}-live.json') == a
                    request('render', dev, r)
                    if not i:
                        request('save', dev, r)
                for i in '3456':
                    request('render', dev, 'A' + i)
                assert request('check', dev, 'end') == initial
                assert read(out / f'{dev}_end-live.json') == a
    finally:
        if proc.poll() is None:
            try:
                proc.stdin.write(b'{"op":"quit"}\n')
                proc.stdin.close()
            except OSError:
                pass
        for line in proc.stdout:
            log.write(line)
        proc.wait()
    assert proc.returncode == 0


def reopen(out, env):
    for blend in [BASE, *sorted(out.glob('*.blend'))]:
        name = blend.stem
        with (out / f'{name}.log').open('xb') as log:
            sp.run(CMD + [blend, '--python', PATHS, '--python', HERE.parent / 'inspect_file.py',
                          '--', out / f'{name}.json'], env=env, stdout=log, stderr=sp.STDOUT, check=True)
        report = (out / f'{name}.log').read_bytes().split(b'SENESCHAL_PATHS ', 1)[1].splitlines()[0]
        assert json.loads(report)['total'] == 0


if __name__ == '__main__':
    if not __debug__ or not (ROOT / 'control-queue-01/mcp-released.txt').is_file():
        raise SystemExit('Require assertions and release marker')
    out = LANE / datetime.now().strftime('run-%Y%m%d-%H%M%S')
    out.mkdir()
    print(out, flush=True)
    verify(out, 'before')
    env = os.environ.copy()
    for key in ('BLENDER_USER_RESOURCES', 'BLENDER_USER_CONFIG', 'TEMP', 'TMP'):
        path = out / key
        path.mkdir()
        env[key] = str(path)
    try:
        with (out / 'worker.log').open('xb') as log, (out / 'cycles.log').open('xb') as debug, \
                (out / 'requests.jsonl').open('x') as times:
            run_series(out, env, log, debug, times)
        reopen(out, env)
    finally:
        verify(out, 'after')
    sp.run([sys.executable, '-B', HERE / 'report.py', out], check=True)
