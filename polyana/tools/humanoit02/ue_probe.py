"""Run a bounded read or an explicitly named test on the Humanoit02 copy only."""
import importlib.util, json, os, re, sys
from pathlib import Path
src=Path(__file__).resolve().parent
lab=Path(sys.argv[1]).resolve()
run=sys.argv[2]
assert lab==Path('C:/Polyana/00/03_Codex/Humanoit02') and re.fullmatch('ue[A-Z][0-9]*',run)
spec=importlib.util.spec_from_file_location('groom_mcp',src.parents[1]/'anna/c1/hair12/ue/mcp.py')
mcp=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mcp)
mcp.PROJECT=str(lab/'UE59/AnnaC1.uproject')
instance,call=mcp.connect()
assert int(instance['processId'])==int((lab/'logs'/f'{run}.pid').read_text())
action=sys.argv[3]
def invoke(tool,**kwargs):
    return call('call_tool',toolset_name=mcp.TOOLS,tool_name=tool,arguments=kwargs)
if action=='docs':
    docs=invoke('read_me')
    (lab/'logs'/'ue_help.txt').write_text(docs,encoding='utf-8')
    print(docs[:200])
elif action=='lookup':
    for name in sys.argv[4:]:
        assert re.fullmatch(r'[.a-zA-Z0-9_]+',name)
        doc=invoke('get_symbol',name=name)
        (lab/'logs'/('symbol_'+name+'.txt')).write_text(doc,encoding='utf-8')
        print(name,len(doc))
elif action=='end_preview':
    assert (lab/'evidence'/run/'error.txt').is_file()
    code=f"""import unreal as u,json
from pathlib import Path
assert '-HumanoitLab={run} ' in u.SystemLibrary.get_command_line()
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
w=ed.get_game_world()
assert w and w.get_path_name()=='/Game/Tests/UEDPIE_0_L_Anna_C1.L_Anna_C1'
cam,=u.GameplayStatics.get_all_actors_with_tag(w,'HLTest')
pc=u.GameplayStatics.get_player_controller(w,0)
view=u.GameplayStatics.get_player_camera_manager(w,0)
Path({str(lab/'evidence'/run/'camera.json')!r}).write_text(json.dumps(dict(cam=cam.get_actor_location().to_tuple(),eye=view.get_camera_location().to_tuple())))
u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()"""
    print(invoke('execute_python',script=dict(content=code,language='Python'))[:500])
else:
    ids=[p['id'] for p in json.loads((src/'residents.json').read_text(encoding='utf8'))]
    assert action in ['ground','check','parents','support','trim','fixtrim','release','group','pilot','verify','scene','show','overview','motion'] or action in [p+'_'+case for case in ids for p in ('audit','import')]
    code=f"""import unreal as u,runpy
from pathlib import Path
lab=Path({lab.as_posix()!r})
assert '-HumanoitLab={run} ' in u.SystemLibrary.get_command_line()
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert editor.get_editor_world().get_path_name() in {([mcp.MAP,'/Game/Tests/L_Anna_C1.L_Anna_C1','/Game/Townsfolk/TownLineup.TownLineup'] if action=='release' else [mcp.MAP])!r} and editor.get_game_world() is None
g=runpy.run_path(str(Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'))['require_copy']
allow={ids!r}+['Shared','TownLineup']
g(lab.parent/'Anna_C1/UE59_FigureW/AnnaC1.uproject',lab/'UE59/AnnaC1.uproject','5.9','/Game/Townsfolk',['/Game/Townsfolk/'+v for v in allow])
result=runpy.run_path({(src/'ue_scene.py').as_posix()!r},init_globals={{'lab':lab,'job':{action!r},'run':{run!r}}})
"""
    reply=invoke('execute_python',script=dict(content=code,language='Python'))
    print(reply[:1400])
    if 'Traceback (' in reply or '"success":false' in reply:sys.exit(1)
