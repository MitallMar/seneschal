"""Render existing named cameras into a fresh directory, without saving the blend."""
from pathlib import Path
import runpy
import bpy
import math
from mathutils import Vector

api = runpy.run_path(str(Path(__file__).with_name("_review.py")))
p = api["cli"](__doc__, meshes=False)
p.add_argument("--camera", action="append", required=True, help="Camera object name, repeatable")
p.add_argument("--target", nargs=3, type=float, metavar=("X", "Y", "Z"),
               help="Optional shared target in world Blender units for measuring distances")
p.add_argument("--percent", type=int, default=50)
p.add_argument("--samples", type=int, default=8)
opt = api["args"](p)
if not (1 <= opt.percent <= 100 and opt.samples >= 1):
    p.error("Expected percent 1..100 and positive samples")
if opt.target and not all(math.isfinite(x) for x in opt.target):
    p.error("Expected finite target")
s = bpy.context.scene
cameras = [s.objects.get(name) for name in opt.camera]
if any(not cam or cam.type != "CAMERA" for cam in cameras):
    p.error("Camera not found in active scene")
if len(set(opt.camera)) != len(cameras):
    p.error("Duplicate camera")
opt.out.mkdir(parents=True, exist_ok=False)
r = s.render
r.engine = "CYCLES"
s.cycles.device = "CPU"
s.cycles.samples = opt.samples
s.cycles.use_denoising = True
r.resolution_percentage = opt.percent
r.use_border = r.use_crop_to_border = r.use_compositing = r.use_sequencer = False
r.use_multiview = False
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.use_file_extension = True
r.use_persistent_data = True
rows = []
for number, camera in enumerate(cameras, start=1):
    s.camera = camera
    bpy.context.view_layer.update()
    name = f"view-{number:02d}.png"
    path = opt.out.resolve() / name
    r.filepath = str(path)
    if "FINISHED" not in bpy.ops.render.render(write_still=True) or not path.is_file():
        raise RuntimeError(f"Failed to render {name}")
    position = camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation
    row = dict(file=name, camera=camera.name, world_position=list(position))
    if opt.target:
        row["distance_bu"] = (position - Vector(opt.target)).length
        if s.unit_settings.system != "NONE":
            row["distance_m"] = row["distance_bu"] * s.unit_settings.scale_length
    rows.append(row)
api["save"](opt.out / "views.json", dict(frame=s.frame_current, percent=opt.percent,
            samples=opt.samples, target=opt.target, views=rows))
