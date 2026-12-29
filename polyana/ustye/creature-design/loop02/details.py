"""Physical close-up cameras at the two critical material changes, frame 1 in both stands."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'loop01'))
import bpy,render,stage
cap,out,name=sys.argv[sys.argv.index('--')+1:]
sys.path.insert(0,cap)
folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
s.render.use_compositing=False;s.render.use_border=False;s.render.use_multiview=False
render.setup(s,20,1152,830)
stage.camera(s,'Jaw', (2.12,-.41,1.48),(.616,.197,.183),.634)
stage.camera(s,'Elbow',(-.81,-2.16,1.85),(-.32,-.46,.06),.61)
for view in ['Jaw','Elbow']:
    render.capture(s,folder,view,1,view,False,name)
