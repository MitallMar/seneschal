"""One local MV-Adapter inference. Keep its Diffusers dependencies out of ComfyUI."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
from types import ModuleType

ROOT = Path(os.environ["LOCALAPPDATA"]) / "Seneschal/Views"
SRC = ROOT / "MV-Adapter"
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
sys.path.insert(0, str(SRC))


def camera_only():
    # Upstream mesh_utils imports a CUDA rasterizer for texturing. I2MV only uses
    # camera.py and its LIST_TYPE annotation, so don't load mesh/render or training.
    from typing import Union
    import numpy as np
    import torch

    for suffix in ("utils", "utils.mesh_utils"):
        name = "mvadapter." + suffix
        pkg = sys.modules[name] = ModuleType(name)
        pkg.__path__ = [str(SRC / name.replace(".", "/"))]
    types = sys.modules[name + ".utils"] = ModuleType(name + ".utils")
    types.LIST_TYPE = Union[list, np.ndarray, torch.Tensor]
    from mvadapter.utils.mesh_utils.camera import get_orthogonal_camera
    return get_orthogonal_camera


def run(a):
    import torch
    from PIL import Image, ImageOps
    from diffusers import AutoencoderKL
    camera = camera_only()
    from mvadapter.utils.geometry import get_plucker_embeds_from_cameras_ortho
    from mvadapter.pipelines.pipeline_mvadapter_i2mv_sdxl import MVAdapterI2MVSDXLPipeline
    from mvadapter.schedulers.scheduling_shift_snr import ShiftSNRScheduler
    print("Device", torch.cuda.get_device_name(), flush=True)
    if a.check:
        return
    start = time.perf_counter()
    torch.manual_seed(a.seed)
    angles = [0, 45, 90, 180, 270, 315] if a.views == 6 else [0, 90, 180, 270]
    with Image.open(a.directory / "ref.png") as im:
        im = ImageOps.exif_transpose(im).convert("RGBA")
        bbox = im.getchannel("A").point(lambda x: 255 if x >= 64 else 0).getbbox()
        if not bbox:
            raise ValueError("Empty foreground")
        side = round(a.size * .90)
        obj = ImageOps.contain(im.crop(bbox), (side, side), Image.Resampling.LANCZOS)
        ref = Image.new("RGB", (a.size, a.size), (127, 127, 127))
        ref.paste(obj, ((a.size-obj.width)//2, (a.size-obj.height)//2), obj.getchannel("A"))
        ref.save(a.directory / "condition.png")
    opts = dict(torch_dtype=torch.float16, local_files_only=True, use_safetensors=True)
    vae = AutoencoderKL.from_pretrained(str(ROOT / "vae"), **opts)
    pipe = MVAdapterI2MVSDXLPipeline.from_pretrained(
        str(ROOT / "sdxl"), vae=vae, variant="fp16", add_watermarker=False, **opts)
    pipe.scheduler = ShiftSNRScheduler.from_scheduler(
        pipe.scheduler, shift_mode="interpolated", shift_scale=8.0)
    # No training initialization. Check that weights cover every new parameter.
    from safetensors import safe_open
    pipe.init_custom_adapter(num_views=a.views, copy_attn_weights=False)
    weights = ROOT / ("adapter-beta/mvadapter_i2mv_sdxl_beta.safetensors"
                      if getattr(a,"beta",False) else "adapter/mvadapter_i2mv_sdxl.safetensors")
    with safe_open(weights, framework="pt", device="cpu") as f:
        keys = set(f.keys())
    wanted = {k for k in pipe.unet.state_dict() if ".processor." in k}
    missing = (wanted | set(pipe.cond_encoder.state_dict())) - keys
    if missing or not wanted:
        raise RuntimeError(f"Incomplete adapter {len(wanted)} keys, missing {sorted(missing)[:3]}")
    pipe.load_custom_adapter(str(weights.parent), weight_name=weights.name, local_files_only=True)
    pipe.to(device="cuda", dtype=torch.float16)
    pipe.cond_encoder.to(device="cuda", dtype=torch.float16).eval()
    pipe.unet.eval()
    pipe.enable_vae_slicing()
    # Each worker renders once. Release both CLIPs after prompt encoding, then
    # the camera encoder after its only pass, before the large denoising batch.
    encode = pipe.encode_prompt
    def encode_once(*args, **kwargs):
        result = encode(*args, **kwargs)
        pipe.text_encoder.cpu()
        pipe.text_encoder_2.cpu()
        torch.cuda.empty_cache()
        return result
    pipe.encode_prompt = encode_once
    def release_camera(module, args, output):
        module.cpu()
        torch.cuda.empty_cache()
        print("Denoising start MiB", round(torch.cuda.memory_allocated()/2**20), flush=True)
    pipe.cond_encoder.register_forward_hook(release_camera)
    cams = camera(elevation_deg=[0]*a.views, distance=[1.8]*a.views, left=-.55, right=.55,
                  bottom=-.55, top=.55, azimuth_deg=[x - 90 for x in angles], device="cuda")
    controls = get_plucker_embeds_from_cameras_ortho(cams.c2w, [1.1]*a.views, a.size)
    with torch.inference_mode():
        images = pipe((a.directory / "subject.txt").read_text(encoding="utf-8"),
                      height=a.size, width=a.size, num_inference_steps=a.steps,
                      guidance_scale=3.0, num_images_per_prompt=a.views,
                      control_image=((controls + 1) / 2).clamp(0, 1),
                      control_conditioning_scale=1., reference_image=ref,
                      reference_conditioning_scale=a.strength,
                      negative_prompt="watermark, ugly, deformed, noisy, blurry, low contrast",
                      cross_attention_kwargs={"scale": 1.0},
                      generator=torch.Generator(device="cuda").manual_seed(a.seed)).images
    for angle, image in zip(angles, images, strict=True):
        image.save(a.directory / f"angle_{angle:03}.png")
    data = dict(angles=angles, weights=weights.name, size=a.size, steps=a.steps, seed=a.seed, strength=a.strength,
                seconds=round(time.perf_counter()-start, 2),
                peak_torch_mib=round(torch.cuda.max_memory_allocated() / 2**20))
    (a.directory / "run.json").write_text(json.dumps(data, indent=2))
    print(data, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path, nargs="?")
    p.add_argument("--check", action="store_true")
    p.add_argument("--beta", action="store_true", help="Load the separate SDXL beta checkpoint")
    p.add_argument("--views", type=int, choices=[4, 6], default=6)
    p.add_argument("--size", type=int, choices=[512, 640, 768], default=768)
    p.add_argument("--steps", type=int, default=30)
    p.add_argument("--strength", type=float, default=1.)
    p.add_argument("--seed", type=int, default=42)
    run(p.parse_args())
