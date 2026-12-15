import bpy as b, sys
from pathlib import Path
S=b.context.scene;D=b.data
out=Path(D.filepath).parent
final=sys.argv[-1]=='final'
if not final:
    for lc in b.context.view_layer.layer_collection.children:
        if lc.name not in ['M01 • Мельница','M03 • Двор · схема','valley','MillCart | Complete']:lc.exclude=True
S.render.use_persistent_data=True
S.render.resolution_percentage=100 if final else 44
S.cycles.samples=22 if final else 5
S.cycles.max_bounces=5
cp=b.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
for dev in cp.devices:dev.use=(dev.type=='OPTIX')
if any(d.use for d in cp.devices):S.cycles.device='GPU'
for camera in ('Cart','Wheat','Yard','Spokes'):
    S.camera=D.objects['Mill | '+camera]
    S.render.filepath=str(out/(camera+('' if final else '-preview')+'.png'))
    b.ops.render.render(write_still=True)
