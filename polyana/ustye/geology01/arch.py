"""Weathered limestone bridge. Station heights in metres relative to the deck ends."""
import json, math, struct, subprocess, sys
from pathlib import Path
out=Path(sys.argv[1])
rings=[]
for i in range(-24,25):
    t=i/24
    x=t*7
    z=.99*(1-t*t)+.18*math.sin(5*t)
    top=.24*(1-t*t)+.026*math.cos(12*t)
    h=.65+3.26*(abs(t)**3.0)+.16*math.cos(7*t)+.049*math.cos(22*t)
    w=.985+1.23*t*t+.076*math.sin(17*t)+.093*math.cos(6*t)
    jitter=.09*math.cos(32*t)
    # After x rotation into Godot's ground plane local X points down and Y towards the far shore.
    section=[(0,-w*.8),(.06,-w-.035),(.24,-w-.136-jitter),(.33,-w+.03),(.42,-w-jitter),
             (.62*h,-w*.81-jitter),(.77*h,-w*.72-jitter),(h,-w*.22),(.94*h,.37*w),
             (.80*h,w*.58),(.6*h,w*.91+jitter),(.38,w-.04),(.22,w+.17+jitter),(.09,w),(.012,.74*w)]
    outline=','.join(f'({a-top:.5f},{b-z:.5f})' for a,b in section)
    rings.append(f'({x:.5f},[{outline}])')
src=out/'source'/'neck.sculta'
src.write_text('units("m")\nneck = loft(['+','.join(rings)+']) | rot(0,90,0) | flat()\n',encoding='utf8')
dest=out/'Etude'/'kits'/'neck.glb'
p=subprocess.run(['C:/Polyana/Tools/Sculta/0.5.1/sculta.exe','eval','--strict','--scene','--out',dest,src],text=True,encoding='utf8',capture_output=True)
if p.returncode:raise SystemExit(p.stderr[:400])
buf=dest.read_bytes()
mesh=json.loads(buf[20:20+struct.unpack_from('<I',buf,12)[0]])['nodes'][0]['extras']['sculta']
print(mesh)
assert mesh['watertight'] and mesh['non_manifold_edges']==0 and abs(mesh['size'][0]-14)<.001
