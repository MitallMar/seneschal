from client import *
c=connect("Base")
for action in ["","editor_request_begin_play","","editor_request_end_play",""]:
    src="import unreal as u\ns=u.get_editor_subsystem(u.LevelEditorSubsystem)\n"
    if action:src+="s."+action+"()\n"
    src+="print('BENCH_PLAY',s.is_in_play_in_editor(),u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world())"
    t=time.perf_counter()
    print(action,c.py(src),round(time.perf_counter()-t,3))
    if action:time.sleep(2)
