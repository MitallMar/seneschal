"""Check a Vesper_Hall.blend in a private Windows MCP session. Pass venv and file."""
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
here=here.parent/'baku'/'mcp'
venv=Path(sys.argv[1]).resolve()
scene=Path(sys.argv[2]).resolve(strict=True)
assert scene.name=='Vesper_Hall.blend' and __debug__
out=scene.parent/('check-'+str(time.time_ns()))
verify_only=False
addon = venv/'Lib/site-packages/blender_mcp/bundled/addon.py'
assert hashlib.sha256(addon.read_bytes()).hexdigest() == 'ad98efe466525b3df9bf6c296cfca6eb40e73c703ae523bae6948cbe29ee9dee'
exe = Path(os.environ['ProgramFiles'])/'Blender Foundation/Blender 5.2/blender.exe'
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

def close(proc):
    if proc:
        try:
            proc.wait(timeout=10)
        except sp.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=10)

editor = server = monitor = None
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
    def execute(code):
        response=call('execute_blender_code',code=f'import bpy,os;assert os.getpid()=={editor.pid} and not bpy.app.background;'+code)
        print(response[:1400])
        assert 'HALL_OK' in response
    execute(f'assert not bpy.data.filepath;bpy.ops.wm.open_mainfile(filepath={str(scene)!r},load_ui=False,use_scripts=False);print("HALL_OK")')
    execute(f'assert bpy.data.filepath=={str(scene)!r};'+"""
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
s=bpy.context.scene
d=bpy.data
c=d.collections['Vesper | Display']
assert len(c.children)==6 and s.camera.name=='Hall'
meshes=[o for o in c.all_objects if o.type=='MESH']
assert len(meshes)==82 and all(o.data.materials and o.parent for o in meshes)
assert all(i.packed_file for i in d.images if i.source=='FILE')
for cam in ['Hall','Display']:
    points=[world_to_camera_view(s,d.objects[cam],o.matrix_world@Vector(v)) for o in meshes for v in o.bound_box]
    assert all(0 < p.x < 1 and 0 < p.y < 1 for p in points)
    print(cam,[(round(min(p[i] for p in points),3),round(max(p[i] for p in points),3)) for i in (0,1)])
print("HALL_OK",len(meshes),sum(len(o.data.vertices) for o in meshes),[child.name for child in c.children])
bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None,first_interval=.6)
""")
finally:
    (out/'stop').touch()
    if server:
        server.stdin.close()
    close(monitor)
    close(server)
    close(editor)
    print('Exit codes',[(p.pid,p.returncode) for p in (monitor,server,editor) if p])
