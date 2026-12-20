"""One unchanged front, three independent FLUX.2 Klein edits, identical framing to MV."""
from pathlib import Path
import argparse
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import Graph, MODEL
from check import verify

VIEWS = [
    ("90° · лицо влево", "left", "Rotate this shell plate exactly 90 degrees about its upright vertical axis. "
     "Show its narrow edge in a strict side elevation. The concave face points left, the smooth convex back bulges to the right. "
     "The amber lobe is on the far edge and mostly hidden. The four front spots are out of sight."),
    ("180° · оборот", "back", "Turn the shell plate around 180 degrees about the upright vertical axis. "
     "Show the reverse side only. Its back is an uninterrupted, gently convex, smooth plain ivory dome. "
     "The single amber rim lobe is now at the upper RIGHT. The spotted hollow face is completely hidden behind the dome."),
    ("270° · лицо вправо", "right", "Rotate this shell plate exactly 90 degrees about its upright vertical axis. "
     "Show its narrow edge in a strict side elevation. The concave face points right, the smooth convex back bulges to the left. "
     "The single amber lobe is on the near edge and visible at the top. The four front spots are out of sight.")]
KEEP = (" Keep its original height, upright position, ivory material, painterly gouache strokes, "
        "soft diffuse light and gray background. Orthographic camera at object height, one complete object.")


def make(port, ref, prefix, seed, prompts):
    g = Graph(port, "KleinTurn/"+prefix, .48)
    a = g.add
    image = a("LoadImage", [0, 0], "01   Утверждённый анфас", [382, 402], image=ref)
    front = a("ImageScaleToTotalPixels", [0, 465], "Формат", [382, 110],
              image=image, upscale_method="lanczos", megapixels=1., resolution_steps=16)
    model = a("UNETLoader", [0, 640], "Klein 4B", [382, 90], unet_name=MODEL, weight_dtype="default")
    clip = a("CLIPLoader", [0, 795], "Qwen 3", [382, 108],
             clip_name="qwen_3_4b.safetensors", type="flux2", device="default")
    vae = a("VAELoader", [0, 970], "FLUX.2", [382, 64], vae_name="flux2-vae.safetensors")
    latent_ref = a("VAEEncode", [0, 1100], "Один референс", [382, 55], pixels=front, vae=vae)
    w, _ = a("GetImageSize", [0, 1220], "Размер", [382, 95], image=front)
    noise = a("RandomNoise", [460, 1170], "Зерно трёх видов", [315, 88], noise_seed=seed)
    sampler = a("KSamplerSelect", [460, 1320], "Метод", [315, 60], sampler_name="euler")
    sigmas = a("Flux2Scheduler", [835, 1170], "Шаги", [286, 104], width=(w,0), height=(w,1), steps=4)
    empty = a("EmptyFlux2LatentImage", [835, 1340], "Размер", [286, 104],
              width=(w,0), height=(w,1), batch_size=1)
    results = [front]
    for i, ((title, key, _), prompt) in enumerate(zip(VIEWS, prompts, strict=True)):
        y = 390 * i
        c = a("CLIPTextEncode", [460, y], title, [470, 306], clip=clip, text=prompt)
        pos = a("ReferenceLatent", [996, y], "Анфас", [207, 63], conditioning=c, latent=latent_ref)
        neg = a("ConditioningZeroOut", [996, y+147], "CFG 1", [207, 60], conditioning=pos)
        cfg = a("CFGGuider", [1260, y], "Управление", [224, 120],
                model=model, positive=pos, negative=neg, cfg=1.)
        sample = a("SamplerCustomAdvanced", [1540, y], "Поворот", [252, 152],
                   noise=noise, guider=cfg, sampler=sampler, sigmas=sigmas, latent_image=empty)
        frame = a("VAEDecode", [1540, y+214], "Рисунок", [252, 57], samples=sample, vae=vae)
        a("SaveImage", [1850, y], title, [289, 321], images=frame, filename_prefix=prefix+"/raw/"+key)
        results.append(frame)
    batch = results[0]
    for i, frame in enumerate(results[1:]):
        batch = a("ImageBatch", [2210, 185*i], f"Виды 1–{i+2}", [220, 68], image1=batch, image2=frame)
    bg = a("LoadBackgroundRemovalModel", [2210, 555], "Силуэты", [255, 72], bg_removal_name="birefnet.safetensors")
    masks = a("RemoveBackground", [2210, 715], "Четыре маски", [255, 90],
              bg_removal_model=bg, image=batch, resolution=1024)
    sheet = a("SeneschalSheet", [2210, 905], "Общий масштаб", [255, 78], images=batch, masks=masks)
    a("SaveImage", [2530, 0], "Анфас · влево / оборот · вправо", [634, 735],
      images=sheet, filename_prefix=prefix+"/Sheet")
    a("SaveImage", [2530, 820], "Четыре PNG", [370, 405], images=(sheet[0],1), filename_prefix=prefix+"/View")
    return g.finish()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("dest", type=Path)
    p.add_argument("--ref", default="Seneschal/MV/ustye_style/turn.png")
    p.add_argument("--prefix", default="Seneschal/KleinTurn")
    p.add_argument("--port", type=int, default=8193)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--prompts", type=Path)
    args = p.parse_args()
    prompts = ([v[2]+KEEP for v in VIEWS] if args.prompts is None
               else json.loads(args.prompts.read_text(encoding="utf-8-sig")))
    ui, api = make(args.port, args.ref, args.prefix, args.seed, prompts)
    verify(ui, api)
    args.dest.mkdir(exist_ok=True, parents=True)
    for name, obj in [("02_Klein_Turn",ui), ("02_Klein_Turn_api",api)]:
        (args.dest/(name+".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
