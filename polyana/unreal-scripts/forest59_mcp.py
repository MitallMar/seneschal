"""Пульт для открытой копии Великого Леса в UE 5.9. По умолчанию только чтение."""
import json
import sys
import urllib.request
from pathlib import Path
from itertools import count

PROJECT = 'C:/Polyana/Unreal/Forest59_1212/Polyana.uproject'
MAP = '/Game/Polyana/Maps/L_TerrainTest.L_TerrainTest'
TOOLS = 'editor_toolset.toolsets.python_scripting.PythonScriptingTools'


def connect():
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
    ids = count(1)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def rpc(method, params, notify=False):
        data = dict(jsonrpc='2.0', method=method, params=params)
        if not notify:
            data['id'] = next(ids)
        req = urllib.request.Request('http://127.0.0.1:8000/mcp', json.dumps(data).encode(), headers)
        with opener.open(req, timeout=20) as response:
            sid = response.headers.get('Mcp-Session-Id')
            if sid:
                headers['Mcp-Session-Id'] = sid
            if notify:
                return
            raw = response.read().decode().strip()
            for line in raw.split('data: ') if raw.startswith(('data:', 'event:')) else [raw]:
                line = line.strip()
                if not line.startswith('{'):
                    continue
                reply = json.loads(line)
                if reply.get('id') == data['id']:
                    if 'error' in reply:
                        raise RuntimeError(reply['error'])
                    return reply['result']
            raise RuntimeError('Нет ответа MCP. Перед повтором проверить состояние сцены.')

    init = rpc('initialize', dict(protocolVersion='2025-11-25', capabilities={},
                                clientInfo=dict(name='Forest59', version='1')))
    instance = init['_meta']['com.epicgames.unrealengine/instance']
    if not instance['engineVersion'].startswith('5.9.') or not Path(instance['projectFile']).samefile(PROJECT):
        raise RuntimeError('Открыт другой проект или версия Unreal')
    rpc('notifications/initialized', {}, True)

    def call(name, **args):
        reply = rpc('tools/call', dict(name=name, arguments=args))
        if reply.get('isError'):
            raise RuntimeError(reply['content'])
        return reply['content'][0]['text']
    return instance, call


CONTEXT = f"""import unreal as ue
ed=ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
world=ed.get_editor_world()
actors=ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
captures=[a for a in actors if a.get_actor_label()=='GF_Capture']
def dirty():
    return sorted(p.get_path_name() for p in ue.EditorLoadingAndSavingUtils.get_dirty_map_packages())
status=dict(world=world.get_path_name(),game=ed.get_game_world(),count=len(actors),capture=[a.get_path_name() for a in captures],camera=ed.get_level_viewport_camera_info(),dirty=dirty(),atlas=ue.SystemLibrary.get_console_variable_int_value('r.LumenScene.SurfaceCache.AtlasSize'),nanite=ue.SystemLibrary.get_console_variable_int_value('r.Nanite.MaxVisibleAssemblyParts'))
if status['world'] != '{MAP}' or status['game'] is not None:
    raise RuntimeError('Другая карта или активна игра')
"""

PROBE = """
import runpy
if len(captures)!=1 or not isinstance(captures[0],ue.SceneCapture2D):
    raise RuntimeError('Не найдена единственная камера GF_Capture')
a=captures[0]
package='/Game/__ExternalActors__/Polyana/Maps/L_TerrainTest/5/HT/SWYD5EIKH9MUPO4OM3CDDO'
runpy.run_path('C:/Users/Admin/.codex/skills/unreal-editor-automation/scripts/guard.py')['require_copy'](
    'C:/Polyana/Unreal/Polyana/Polyana.uproject','C:/Polyana/Unreal/Forest59_1212/Polyana.uproject',
    '5.9','/Game/__ExternalActors__/Polyana/Maps/L_TerrainTest',[package])
if a.get_path_name()!=status['world']+':PersistentLevel.SceneCapture2D_UAID_345A60C5EBF3541C03_1489607249':
    raise RuntimeError('Изменился путь камеры')
hidden=a.is_temporarily_hidden_in_editor
before=hidden()
try:
    a.set_is_temporarily_hidden_in_editor(not before)
    during=hidden()
finally:
    a.set_is_temporarily_hidden_in_editor(before)
status['hidden_states']=[before,during,hidden()]
status['dirty_after']=dirty()
if status['hidden_states']!=[before,not before,before] or status['dirty_after']!=status['dirty']:
    raise RuntimeError(str(status))
"""


def inspect_scene(probe=False):
    instance, call = connect()
    result = call('call_tool', toolset_name=TOOLS, tool_name='execute_python',
                  arguments=dict(script=dict(content=CONTEXT + (PROBE if probe else '') + 'status', language='Python')))
    status = json.loads(json.loads(result)['returnValue'])
    return dict(project=instance['projectFile'], version=instance['engineVersion'], pid=instance['processId'], **status)


if __name__ == '__main__':
    print(json.dumps(inspect_scene(sys.argv[1:] == ['--probe']), ensure_ascii=False, indent=2))
