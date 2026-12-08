# Запасной канал к Unreal MCP через Blender (08.12.2026).
# Когда Unreal перезапускали, мост `unreal` в приложении Claude сдаётся (state: failed) до перезапуска Claude.
# Сервер Unreal при этом жив на 127.0.0.1:8000/mcp — к нему можно обратиться из Python Blender (execute_blender_code).
import json, urllib.request, builtins
URL = 'http://127.0.0.1:8000/mcp'
def _post(payload, sid=None):
    h = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
    if sid: h['Mcp-Session-Id'] = sid
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers=h, method='POST')
    with urllib.request.urlopen(req, timeout=600) as r:
        body = r.read().decode('utf-8', 'ignore'); sid2 = r.headers.get('Mcp-Session-Id')
    if 'data:' in body[:40]:
        body = '\n'.join(l[5:].strip() for l in body.splitlines() if l.startswith('data:'))
    return (json.loads(body) if body.strip() else None), sid2
def connect():
    r, sid = _post({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'blender-bridge', 'version': '1'}}})
    _post({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, sid)
    builtins._UE_SID = sid
    return sid
def ue(tool_name, args, toolset=None):
    """Как unreal__call_tool: ue('run_python', {...}, 'agent_tools.toolsets.python_tools.AgentPythonTools')."""
    p = {'tool_name': tool_name, 'arguments': args}
    if toolset: p['toolset_name'] = toolset
    r, _ = _post({'jsonrpc': '2.0', 'id': 7, 'method': 'tools/call', 'params': {'name': 'call_tool', 'arguments': p}}, builtins._UE_SID)
    res = r.get('result', r)
    return ''.join(c.get('text', '') for c in res.get('content', []))
def py(code):
    t = ue('run_python', {'code': code, 'transaction': False}, 'agent_tools.toolsets.python_tools.AgentPythonTools')
    try: return json.loads(json.loads(t)['returnValue'])['stdout']
    except Exception: return t
