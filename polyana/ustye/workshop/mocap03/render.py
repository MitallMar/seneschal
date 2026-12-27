"""Direct execution of ComfyUI's native Wan nodes. Use installed ComfyUI Python.
The only visual input to 'edge' is a still and a black and white line movie.
"""

import json
from pathlib import Path
import sys
import time
import argparse
import gc

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from runtime import setup, sha, EXPECTED, FUN

PROMPT = (
    "Three synchronized views of the exact same colorful low-poly fantasy hound, "
    "in a single wide horizontal three-panel technical animation. "
    "On the left the beast is seen head-on, in the center from its right side facing right, "
    "on the right from behind the left shoulder facing left. It raises one yellow front paw, "
    "swings it and puts it back down. All three views show the exact same phase of the same leg movement. "
    "The blue front foot and both hind feet stay planted. "
    "Keep the original large bright color blocks, ivory head and spikes, green body, "
    "orange and yellow right front leg, turquoise and blue left front leg. "
    "Matte flat colors on a solid dark slate backdrop. Three locked cameras, constant scale, one shot."
)
NEG = (
    "camera movement, camera shake, pan, zoom, cut, new view, motion blur, text, letters, labels, "
    "watermark, shadows, background objects, grass, duplicate subjects, extra heads, extra legs, "
    "deformed paws, missing limbs, changing colors, color bleed, glitch, monochrome, black and white, "
    "outlines, sketch, low resolution, jpeg artifacts"
)


def options():
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("comfy", type=Path)
    p.add_argument("name")
    p.add_argument("--angle", type=int, choices=(0, 30), default=0)
    p.add_argument("--front", type=int, choices=(0, 10), default=0)
    p.add_argument("--fun", action="store_true")
    p.add_argument("--start", action="store_true")
    p.add_argument("--steps", type=int, default=22)
    p.add_argument("--seed", type=int, default=301277)
    p.add_argument("--strength", type=float, default=1.0)
    p.add_argument("--cfg", type=float, default=5.0)
    p.add_argument("--shift", type=float, default=8.0)
    p.add_argument(
        "--control",
        choices=("edge", "gray", "sparse", "static", "free", "thick", "keys", "edgekeys", "pin", "five"),
        default="edge",
    )
    p.add_argument("--cases", nargs="+", default=["forward", "back"])
    p.add_argument("--stride", type=int, choices=(1, 2, 4), default=1)
    p.add_argument("--codec", action="store_true")
    p.add_argument("--tile", action="store_true")
    p.add_argument("--reference", action=argparse.BooleanOptionalAction, default=True)
    return p.parse_args()


def run(cfg):
    started = time.perf_counter()
    root, comfy = cfg.root.resolve(), cfg.comfy.resolve()
    nodes, Sampling, Vace, Trim, torch, mm = setup(root, comfy)
    import cv2
    import numpy as np

    cv2.setNumThreads(1)
    import folder_paths

    dest = root / "runs" / cfg.name
    dest.mkdir(exist_ok=False, parents=True)
    if torch.cuda.mem_get_info()[0] < 10 * 2**30:
        raise RuntimeError("Not enough free VRAM for an isolated test")
    notes = dict(
        options={k: v for k, v in vars(cfg).items() if k not in ("comfy", "root")},
        events=[],
        prompt=PROMPT,
        negative=NEG,
        files={},
        cuda=torch.version.cuda,
        torch=str(torch.__version__),
    )

    def event(tag):
        torch.cuda.synchronize()
        rec = dict(
            tag=tag,
            sec=round(time.perf_counter() - started, 3),
            allocated_MiB=torch.cuda.max_memory_allocated() // 2**20,
            reserved_MiB=torch.cuda.max_memory_reserved() // 2**20,
            free_MiB=torch.cuda.mem_get_info()[0] // 2**20,
        )
        notes["events"].append(rec)
        print(
            "STAGE", tag, rec["sec"], rec["allocated_MiB"], rec["reserved_MiB"], rec["free_MiB"], flush=True
        )
        (dest / "metrics.json").write_text(json.dumps(notes, indent=2))

    names = {}
    weights = FUN if cfg.fun else EXPECTED
    for path in weights:
        cat, filename = path.split("/")
        if cfg.codec and cat != "vae":
            continue
        real = Path(folder_paths.get_full_path_or_raise(cat, filename)).resolve()
        assert real == (root / "weights/split_files" / path).resolve()
        assert sha(real) == weights[path]
        names[cat] = filename
    event("verified")
    assert not cfg.front or cfg.angle == 30
    guide = root / ("guide30x10" if cfg.front else "guide30" if cfg.angle else "guide")
    reference = cv2.imread(str(guide / "reference.png"))
    ref = torch.from_numpy(reference[:, :, ::-1].copy()).unsqueeze(0).float() / 255.0
    _, H, W, _ = ref.shape
    with torch.inference_mode():
        if not cfg.codec:
            clip = nodes.CLIPLoader().load_clip(names["text_encoders"], "wan", "default")[0]
            text = nodes.CLIPTextEncode()
            pos = text.encode(clip, PROMPT)[0]
            neg = text.encode(clip, NEG)[0]
            event("text")
            del clip
            mm.unload_all_models()
            gc.collect()
            mm.soft_empty_cache()
            model = nodes.UNETLoader().load_unet(names["diffusion_models"], "default")[0]
            patched = Sampling().patch(model, cfg.shift)[0]
            event("diffusion_loaded")
        vae = nodes.VAELoader().load_vae(names["vae"])[0]
        for case in cfg.cases:
            assert case in ("forward", "back")
            file = guide / (case + ".npz")
            with np.load(file) as raw:
                edge = raw["edge"][:: cfg.stride]
                image = raw["bgr"][:: cfg.stride]
            n = len(edge)
            notes["files"][case] = sha(file)
            if cfg.codec:
                x = torch.from_numpy(image[:, :, :, ::-1].copy()).float() / 255.0
                result = vae.decode(vae.encode(x))
                trim = 0
            else:
                mask = None
                control = torch.from_numpy(edge).float().unsqueeze(-1).repeat(1, 1, 1, 3) / 255.0
                if cfg.control == "static":
                    control = control[:1].repeat(n, 1, 1, 1)
                elif cfg.control == "free":
                    control = None
                elif cfg.control == "thick":
                    z = np.stack([cv2.dilate(x, np.ones((2, 2), np.uint8)) for x in edge])
                    control = torch.from_numpy(z).float().unsqueeze(-1).repeat(1, 1, 1, 3) / 255.0
                elif cfg.control == "gray":
                    z = np.stack([cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in image])
                    control = torch.from_numpy(z).float().unsqueeze(-1).repeat(1, 1, 1, 3) / 255.0
                elif cfg.control in ("sparse", "keys", "edgekeys", "pin", "five"):
                    ids = [0, n - 1] if cfg.control == "pin" else [0, n // 2, n - 1]
                    if cfg.control == "five":
                        ids = [0, n // 4, n // 2, n * 3 // 4, n - 1]
                    if cfg.control == "sparse":
                        control[1::2] = 0.5
                    else:
                        if cfg.control in ("keys", "five"):
                            control[:] = 0.5
                        mask = torch.ones(n, H, W)
                        mask[ids] = 0
                        control[ids] = torch.from_numpy(image[ids, :, :, ::-1].copy()).float() / 255.0
                if cfg.fun:
                    assert mask is None and W % 32 == 0 and H % 32 == 0
                    from comfy_extras.nodes_wan import Wan22FunControlToVideo as Fun

                    pre = Fun.execute(
                        pos,
                        neg,
                        vae,
                        W,
                        H,
                        n,
                        1,
                        ref_image=ref if cfg.reference else None,
                        start_image=ref if cfg.start else None,
                        control_video=control,
                    )
                    positive, negative, latent = pre.result
                    trim = 0
                else:
                    pre = Vace.execute(
                        pos,
                        neg,
                        vae,
                        W,
                        H,
                        n,
                        1,
                        cfg.strength,
                        control_video=control,
                        control_masks=mask,
                        reference_image=ref if cfg.reference else None,
                    )
                    positive, negative, latent, trim = pre.result
                    assert trim == int(cfg.reference)
                event(case + "_condition")
                sampled = nodes.common_ksampler(
                    patched, cfg.seed, cfg.steps, cfg.cfg, "uni_pc", "simple", positive, negative, latent
                )[0]
                event(case + "_sample")
                output = Trim.execute(sampled, trim).result[0] if trim else sampled
                if cfg.tile:
                    result = nodes.VAEDecodeTiled().decode(vae, output, 384, 64, 16, 4)[0]
                else:
                    result = nodes.VAEDecode().decode(vae, output)[0]
            result = result.reshape(n, H, W, 3)
            assert torch.isfinite(result).all() and float(result.std()) > 0.02
            decoded = np.ascontiguousarray(
                (result.cpu().numpy()[:, :, :, ::-1] * 255).round().clip(0, 255).astype(np.uint8)
            )
            np.savez_compressed(dest / (case + ".npz"), bgr=decoded)
            assert cv2.imwrite(
                str(dest / (case + ".png")), np.vstack([decoded[0], decoded[n // 2], decoded[-1]])
            )
            event(case + "_saved")
        event("finished")
    print("INFERENCE_OK", cfg.name, flush=True)


if __name__ == "__main__":
    run(options())
