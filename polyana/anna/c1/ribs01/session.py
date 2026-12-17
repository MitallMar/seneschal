"""Emit an A-pose study using the existing Figure T PIE fixture and studio lights."""

from pathlib import Path
import sys

w = Path(__file__).parent
run = sys.argv[1]
assert run.isidentifier() and not (w / run).exists()
base = (w / "play.py").read_text(encoding="utf-8-sig")
studio = (w / "studio.py").read_text(encoding="utf-8-sig")
assert 'run="views"' in studio
start = base.index('    record("default")')
end = base.index("    yield from wait(12)", start)
script = (
    studio[: studio.index("exec((")]
    + "import math\nrun="
    + repr(run)
    + "\n"
    + base[:start]
    + """
    sync.forced_lod=0
    cmd("r.ExposureOffset -1.5")
    manager=u.GameplayStatics.get_player_camera_manager(game,0)
    for letter in ("TVWR" if stage and run.startswith("look") else "W"):
        if run.startswith("look"):
            for name in "VW":
                body.set_morph_target("AnnaForm"+name,float(name==letter))
        yield from wait(55)
        for tag,degrees,distance,z in [
            ("front",0,687,592.5),("three",-38,687,592.5),("side",-90,687,592.5),
            ("rear",180,687,592.5),("torso",0,245,619),("angle",-47,245,619),
            ("line",-90,245,619),("back",147,245,619)]:
            a=math.radians(degrees)
            focus=u.Vector(0,0,z)
            pos=focus+u.Vector(distance*math.sin(a),distance*math.cos(a),0)
            camera.set_actor_location_and_rotation(pos,u.MathLibrary.find_look_at_rotation(pos,focus),False,False)
            yield from wait(44)
            assert (manager.get_camera_location()-pos).length()<0.02
            shot=letter+tag
            record(shot,tag=="front")
            if letter!="R":cmd("shot -nosuffix filename="+(out/(shot+".png")).as_posix())
            yield from wait(4)
            if letter=="R":break
        if stage and letter in "VW":
            for lod in (2,4,6,0):
                sync.forced_lod=lod
                yield from wait(35)
                if lod:record(letter+"lod"+str(lod),True)
"""
    + base[end:]
)
with (w / (run + ".py")).open("x", encoding="utf-8") as f:
    f.write(script)
