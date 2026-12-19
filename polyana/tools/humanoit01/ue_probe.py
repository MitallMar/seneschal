"""Run a bounded read or an explicitly named test on the Humanoit01 copy only."""
import importlib.util, json, os, re, sys
from pathlib import Path
src=Path(__file__).resolve().parent
lab=Path(sys.argv[1]).resolve()
run=sys.argv[2]
assert lab.name=='Humanoit01' and re.fullmatch('ue[A-Z][0-9]*',run)
spec=importlib.util.spec_from_file_location('groom_mcp',src.parents[1]/'anna/c1/hair12/ue/mcp.py')
mcp=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mcp)
mcp.PROJECT=str(lab/'UE59/AnnaC1.uproject')
instance,call=mcp.connect()
assert int(instance['processId'])==int((lab/'logs'/f'{run}.pid').read_text())
action=sys.argv[3]
def invoke(tool,**kwargs):
    return call('call_tool',toolset_name=mcp.TOOLS,tool_name=tool,arguments=kwargs)
if action in ('verify_v3','render_v3','release'):
    code=f"""import unreal as u,runpy
from pathlib import Path
lab=Path({lab.as_posix()!r})
assert '-HumanoitLab={run} ' in u.SystemLibrary.get_command_line()
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert editor.get_editor_world().get_path_name() in ({mcp.MAP!r}, {'/Game/Tests/L_Anna_C1.L_Anna_C1' if action=='release' else mcp.MAP!r}) and editor.get_game_world() is None
g=runpy.run_path(str(Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'))['require_copy']
allow=['CinderV3','BindCinderV3']
g(lab.parent/'Anna_C1/UE59_FigureW/AnnaC1.uproject',lab/'UE59/AnnaC1.uproject','5.9','/Game/Humanoit',['/Game/Humanoit/'+v for v in allow])
result=runpy.run_path({(src/'ue_scene.py').as_posix()!r},init_globals={{'lab':lab,'job':{action!r},'run':{run!r}}})
"""
    print(invoke('execute_python',script=dict(content=code,language='Python'))[:1900])
else:raise ValueError(action)
