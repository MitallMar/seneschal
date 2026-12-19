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
    assert action in ['check','import_raw','import_fit','render','verify','release','mesh','capture','cast','parents','support','group','pilot','linkage','streetcast'] or re.fullmatch('(import|verify|render)_v[23]|(import|audit)_(far|town|bound|merged|game|townue|play|full|street)',action)
    code=f"""import unreal as u,runpy
from pathlib import Path
lab=Path({lab.as_posix()!r})
assert '-HumanoitLab={run} ' in u.SystemLibrary.get_command_line()
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert editor.get_editor_world().get_path_name() in ({mcp.MAP!r}, {'/Game/Tests/L_Anna_C1.L_Anna_C1' if action=='release' else mcp.MAP!r}) and editor.get_game_world() is None
g=runpy.run_path(str(Path.home()/'.codex/skills/unreal-editor-automation/scripts/guard.py'))['require_copy']
allow=['Cinder','CinderFit','BindCinderFit','CinderV2','BindCinderV2','CinderV3','BindCinderV3','HLTurn','HLGame','HLCinderFull','HLCinderPlay','HLCinderStreet']
g(lab.parent/'Anna_C1/UE59_FigureW/AnnaC1.uproject',lab/'UE59/AnnaC1.uproject','5.9','/Game/Humanoit',['/Game/Humanoit/'+v for v in allow])
result=runpy.run_path({(src/'ue_scene.py').as_posix()!r},init_globals={{'lab':lab,'job':{action!r},'run':{run!r}}})
"""
    print(invoke('execute_python',script=dict(content=code,language='Python'))[:1900])
