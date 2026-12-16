"""Подключение только к подтверждённому процессу Forest59 через forest59_mcp."""

import json, sys
from pathlib import Path

work = Path(__file__).resolve().parent

# Copy the sibling forest59_mcp.py from polyana/unreal-scripts into the working folder.
sys.path.insert(0, str(work))
import forest59_mcp as forest


def run(code):
    pid = int((work / "pid").read_text())
    instance, call = forest.connect()
    assert int(instance["processId"]) == pid and instance["engineVersion"].startswith(
        "5.9.0-"
    )
    pre = f"""import unreal as u, os, sys, json, runpy
from pathlib import Path
assert os.getpid()=={pid}
work=Path('{work.as_posix()}')
project=Path('{forest.PROJECT}')
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).samefile(project.parent)
assert u.SystemLibrary.get_engine_version().startswith('5.9.0-')
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
lev=u.get_editor_subsystem(u.LevelEditorSubsystem)
save=u.EditorLoadingAndSavingUtils
def dirty():
    return sorted(p.get_path_name() for p in list(save.get_dirty_map_packages())+list(save.get_dirty_content_packages()))
def editor():
    assert not lev.is_in_play_in_editor() and ed.get_game_world() is None
    w=ed.get_editor_world()
    assert w.get_path_name()=='{forest.MAP}'
    return w
"""
    reply = call(
        "call_tool",
        toolset_name=forest.TOOLS,
        tool_name="execute_python",
        arguments=dict(script=dict(content=pre + code, language="Python")),
    )
    return json.loads(reply)["returnValue"]


if __name__ == "__main__":
    print(
        run(
            "".join(
                Path(f).read_text(encoding="utf-8-sig") + "\n" for f in sys.argv[1:]
            )
            + sys.stdin.read()
        )
    )
