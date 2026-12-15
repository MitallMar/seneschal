"""Only bootstrap the installed MCP add-on in the new GUI. No scene operations."""
import bpy
import importlib.util
import json
import os
from pathlib import Path
import sys

assert not bpy.app.background and not bpy.data.filepath
assert bpy.app.version == (5, 2, 1)
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('orc_mcp', os.environ['ORC_ADDON'])
addon = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = addon
spec.loader.exec_module(addon)
assert addon.ADDON_PROTOCOL_VERSION == 19
addon.register()
addon._blendermcp_unregister_auto_start()
server = addon.BlenderMCPServer('127.0.0.1', 0)
server.start()
assert server.running
host, port = server.socket.getsockname()
server.port = port
assert host == '127.0.0.1' and port != 9876
bpy.types.orc_bridge = server
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.use_auto_save_temporary_files = False
ready = Path(os.environ['ORC_OUT']) / 'ready.json'
tmp = ready.with_suffix('.tmp')
tmp.write_text(json.dumps(dict(pid=os.getpid(), port=port, addon=addon.ADDON_VERSION)))
tmp.rename(ready)
