"""Windows, Python 3.11+. Pass the mcp-for-blender virtual environment and a fresh run name."""
import hashlib
import json
import os
from pathlib import Path
import queue
import subprocess as sp
import sys
import threading
import time

here = Path(__file__).resolve().parent
lane = Path('outputs/baku-orc/v08-1512/mcp').resolve()
venv = Path(sys.argv[1]).resolve()
out = lane / sys.argv[2]
verify_only = sys.argv[3:] == ['--verify-only']
assert __debug__ and out.resolve().parent == lane and out.exists()==verify_only
assert not (lane.parent/'control-queue-01/mcp-released.txt').exists()
assert hashlib.sha256((lane/'base.blend').read_bytes()).hexdigest() == 'ad59d83ae2a51e3236255bdaf736bd74ba1c20dc3540193053ef915d80b5801b'
addon = venv/'Lib/site-packages/blender_mcp/bundled/addon.py'
assert hashlib.sha256(addon.read_bytes()).hexdigest() == 'ad98efe466525b3df9bf6c296cfca6eb40e73c703ae523bae6948cbe29ee9dee'
exe = Path(os.environ['ProgramFiles'])/'Blender Foundation/Blender 5.2/blender.exe'
paths = Path('C:/Polyana/Tools/Seneschal/blend_paths.py')
audit = here.parent/'inspect_file.py'
payload = (here/'step.py').read_text(encoding='utf8')
out.mkdir(exist_ok=verify_only)
env = dict(os.environ, ORC_OUT=str(out), ORC_ADDON=str(addon), BLENDERMCP_NO_UPDATE_CHECK='1',
           BLENDER_MCP_DISABLE_TELEMETRY='1', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
for key in ('BLENDER_USER_RESOURCES','BLENDER_USER_CONFIG','BLENDER_USER_SCRIPTS','BLENDER_USER_EXTENSIONS',
            'BLENDER_USER_DATAFILES','TEMP','TMP','APPDATA','LOCALAPPDATA'):
    (out/key).mkdir(exist_ok=verify_only)
    env[key] = str(out/key)
flags = ['--factory-startup','--disable-autoexec','--python-exit-code','1']
hidden = sp.STARTUPINFO()
hidden.dwFlags |= sp.STARTF_USESHOWWINDOW
hidden.wShowWindow = sp.SW_HIDE
clock = time.perf_counter
rows = []
messages = queue.Queue()

def read(name):
    return json.loads((out/name).read_text(encoding='utf8'))

def inspect(label, path):
    assert not (out/(label+'.log')).exists()
    with (out/(label+'.log')).open('wb') as log:
        sp.run([exe,'--background',*flags,path,'--python',paths,'--python',audit,'--',out/(label+'.json')],
               env=env, stdout=log, stderr=sp.STDOUT, check=True, timeout=90)
    text = (out/(label+'.log')).read_text(encoding='utf8', errors='replace')
    deps = json.loads(text.split('SENESCHAL_PATHS ')[1].splitlines()[0])
    assert deps['total']==0 and not deps['missing'] and not deps['manual']
    return read(label+'.json')

def drain(pipe):
    for line in pipe:
        messages.put(line)
    messages.put(None)

def rpc(method, params, notify=False):
    msg = dict(jsonrpc='2.0', method=method, params=params)
    if not notify:
        msg['id'] = len(rows)+1
    t = clock()
    server.stdin.write((json.dumps(msg)+'\n').encode())
    server.stdin.flush()
    if notify:
        return
    while True:
        line = messages.get(timeout=120)
        if not line:
            raise RuntimeError('MCP stdio closed')
        reply = json.loads(line)
        if 'id' in reply:
            break
    ms = 1000*(clock()-t)
    assert reply['id']==msg['id'] and 'result' in reply, reply
    result = reply['result']
    rows.append(dict(id=msg['id'], method=method, tool=params.get('name'), external=ms,
                     end=time.time_ns()//1000000, response=result))
    with (out/'rpc.jsonl').open('a',encoding='utf8') as f:
        print(json.dumps(rows[-1]),file=f)
    assert not result.get('isError'), result
    return result

def call(name, **args):
    return rpc('tools/call',dict(name=name,arguments=args))['content'][0]['text']

def step(op, stage='', device='', height=1.0):
    cfg = dict(op=op,stage=stage,device=device,height=height,target=editor.pid,audit=str(audit))
    code = '\n'.join(f'{k}={v!r}' for k,v in cfg.items())+'\n'+payload
    response = call('execute_blender_code',code=code)
    if 'ORC_RESULT ' not in response:
        raise RuntimeError(response)
    data = json.loads(response.split('ORC_RESULT ')[-1].splitlines()[0])
    row = rows[-1]
    with (out/'steps.jsonl').open('a',encoding='utf8') as f:
        print(json.dumps(dict(id=row['id'], device=device, stage=stage, op=op, external=row['external'],
                              end=row['end'], result=data)),file=f)
    print(row['id'], device, stage, op, round(row['external'],2), round(data['ms'],2),flush=True)
    return data

def series(device):
    def go(op, stage):
        return step(op,stage,device)
    go('warm','warm')
    initial = go('check','A')
    assert initial['height']==1 and initial['moved']==0
    assert read(device+'_A.live.json')==baseline
    for stage in ['A','A2']:
        go('render',stage)
    go('snapshot','A')
    for suffix in ('','1','2','3'):
        b,r = 'B'+suffix,'R'+suffix
        step('edit',b,device,initial['height'])
        delta = go('check',b)
        assert delta['moved']==27541 and .00499 < delta['lo'] <= delta['hi'] < .00501
        inv = read(device+'_'+b+'.live.json')
        assert {k for k in baseline if baseline[k]!=inv[k]}=={'fnv','evaluated','modifiers'}
        assert inv['fnv'][1]==929680199 and len(inv['modifiers'])==1
        go('render',b)
        if not suffix:
            go('save',b)
        go('rollback',r)
        assert go('check',r)['moved']==0 and read(device+'_'+r+'.live.json')==baseline
        go('render',r)
        if not suffix:
            go('save',r)
    for i in range(3,7):
        go('render','A'+str(i))

def close(proc):
    if proc:
        try:
            proc.wait(timeout=10)
        except sp.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=10)

def check_files():
    for device in ('CPU','GPU'):
        for stage in ('snapshot','B','R'):
            label = device+'_'+stage
            saved = inspect(label,out/(label+'.blend'))
            expected = read(label+'.live.json') if stage=='B' else baseline
            assert saved==expected, (label, [k for k in expected if saved.get(k)!=expected[k]])
    print('All inventories verified')

editor = server = monitor = None
baseline = read('base.json') if verify_only else inspect('base',lane/'base.blend')
assert baseline==read('../../base.json')
if verify_only:
    check_files()
    sys.exit(0)
try:
    start = clock()
    editor = sp.Popen([exe,*flags,'--debug-cycles','--window-geometry','0','0','720','480',
                       '--python',here/'bridge.py'], env=env, startupinfo=hidden,
                      stdout=(out/'editor.log').open('wb'), stderr=sp.STDOUT)
    while not (out/'ready.json').exists():
        assert editor.poll() is None and clock()-start<70, 'See editor.log'
        time.sleep(.01)
    ready = read('ready.json')
    assert ready['pid']==editor.pid and 1024<=ready['port']<=65535 and ready['port']!=9876
    ready['listener_ms'] = (clock()-start)*1000
    env.update(BLENDER_HOST='127.0.0.1',BLENDER_PORT=str(ready['port']))
    server = sp.Popen([venv/'Scripts/python.exe','-I','-B','-X','utf8','-c',
                       'from blender_mcp.server import main; main()','--host','127.0.0.1','--port',env['BLENDER_PORT']],
                      env=env, stdin=sp.PIPE, stdout=sp.PIPE, stderr=(out/'server.log').open('wb'))
    threading.Thread(target=drain,args=(server.stdout,),daemon=True).start()
    rpc('initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='orc',version='1')))
    rpc('notifications/initialized',{},True)
    print(call('get_addon_status')[:300])
    ready['status_ms'] = (clock()-start)*1000
    print(call('get_scene_info')[:120])
    who = step('identity')
    assert who['pid']==editor.pid and who['port']==ready['port'] and who['gui'] and who['path']==''
    ready.update(who, verified_ms=(clock()-start)*1000, server=server.pid)
    (out/'startup.json').write_text(json.dumps(ready))
    step('open')
    monitor = sp.Popen(['pwsh','-NoProfile','-File',here/'memory.ps1',str(editor.pid),str(server.pid),out],
                       stdout=(out/'monitor.log').open('wb'), stderr=sp.STDOUT, creationflags=sp.CREATE_NO_WINDOW)
    for device in ('CPU','GPU'):
        series(device)
        assert monitor.poll() is None, 'See monitor.log'
    step('quit',device='GPU')
finally:
    (out/'stop').touch()
    if server:
        server.stdin.close()
    close(monitor)
    close(server)
    close(editor)
    print('Exit codes',[(p.pid,p.returncode) for p in (monitor,server,editor) if p])
assert editor.returncode==server.returncode==monitor.returncode==0
check_files()
