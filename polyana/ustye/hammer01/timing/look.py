"""One identical studio camera after each manufacturing route."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent.resolve().parent))
import icons
from bpy import context
root=Path(sys.argv[-1])
for k in ('brus','svod2'):
    for path in ('sc','bl'):
        icons.shoot(root/(k+'-'+path)/'ready'/'steel.glb',root/(k+'-'+path+'.png'),400)
print('LOOK_OK')
