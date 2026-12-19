"""Run a read-only or transient Play test in the exact offscreen session just launched."""
import sys,json
from pathlib import Path
import forest59_mcp as api
mode,action=sys.argv[1:3]
assert mode in ('Stage','Live')
root=Path('C:/Polyana/_work/AnnaForest01')
src=Path('C:/Polyana/Unreal/Forest59_1212/Polyana.uproject')
copy=root/'Copy/Polyana.uproject'
expected,control=(copy,src) if mode=='Stage' else (src,copy)
api.PROJECT=expected.as_posix()
pid=int((root/mode/'pid').read_text())
instance,call=api.connect()
assert int(instance["processId"])==pid and instance["engineVersion"].startswith("5.9.0-61469031")
pre=f"""import unreal as u,os,json,runpy
from pathlib import Path
work=Path('{(root/mode).as_posix()}')
assert os.getpid()=={pid} and '-AnnaForest01{mode}' in u.SystemLibrary.get_command_line()
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
game=editor.get_game_world()
if game:
    assert game.get_path_name().startswith("/Game/Polyana/Maps/UEDPIE_") and game.get_path_name().endswith("_L_TerrainTest.L_TerrainTest")
else:
    assert editor.get_editor_world().get_path_name()=='{api.MAP}'
guard=runpy.run_path(str(Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'))['require_copy']
guard(Path('{control.as_posix()}'),Path('{expected.as_posix()}'),'5.9','/Game/Wardrobe',['/Game/Wardrobe/OutfitW'])
def dirty():
    ed=u.EditorLoadingAndSavingUtils
    return [p.get_path_name() for p in list(ed.get_dirty_map_packages())+list(ed.get_dirty_content_packages())]
"""
commands={'play':'assert not editor.get_game_world() and not dirty()\nlevel.editor_request_begin_play()',
          'end':'assert editor.get_game_world()\nlevel.editor_request_end_play()',
          'quit':'assert not editor.get_game_world() and not dirty()\nu.SystemLibrary.quit_editor()',
          'ping':'(dirty(),str(editor.get_game_world()),u.SystemLibrary.get_console_variable_int_value("gf.Anna"))'}
code=commands[action] if action in commands else Path(__file__).with_name(action+'.py').read_text(encoding="utf-8-sig")
reply=call('call_tool',toolset_name=api.TOOLS,tool_name='execute_python',arguments=dict(script=dict(content=pre+code,language='Python')))
print(json.loads(reply)['returnValue'])
