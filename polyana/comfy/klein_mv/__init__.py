"""Lightweight ComfyUI bridge. Only the child interpreter imports MV-Adapter."""
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

import numpy as np
from PIL import Image
import torch

import comfy.model_management as mm
import folder_paths


def pil(tensor):
    return Image.fromarray(tensor.detach().float().cpu().mul(255).round().clamp(0, 255).byte().numpy())


def tensor(image):
    return torch.from_numpy(np.array(image.convert("RGB"))).float().div_(255.0)


class SeneschalTurn:
    CATEGORY = "Seneschal"
    FUNCTION = "turn"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("front_left_back_right",)

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "image": ("IMAGE",), "mask": ("MASK",),
            "subject": ("STRING", {"multiline": True, "default": "high quality"}),
            "seed": ("INT", {"default": 42, "min": 0, "max": 4294967295}),
            "steps": ("INT", {"default": 30, "min": 2, "max": 80}),
            "size": (["768", "640", "512"],),
            "views": (["6", "4"],),
            "strength": ("FLOAT", {"default": 1.0, "min": .1, "max": 2., "step": .05}),
            "swap_profiles": ("BOOLEAN", {"default": False})}}

    def turn(self, image, mask, subject, seed, steps, size, views, strength, swap_profiles):
        if len(image) != 1 or len(mask) != 1:
            raise ValueError("Choose one reference image")
        directory = Path(folder_paths.get_output_directory()) / "Seneschal/MV/raw" / (
            time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8])
        directory.mkdir(parents=True)
        im = pil(image[0, :, :, :3])
        im.putalpha(pil(mask[0]).resize(im.size, Image.Resampling.BILINEAR))
        im.save(directory / "ref.png")
        (directory / "subject.txt").write_text(subject, encoding="utf-8")
        root = Path(os.environ["LOCALAPPDATA"]) / "Seneschal/Views"
        cmd = [str(root/"venv/Scripts/python.exe"), "-I", "-B", "-X", "utf8",
               str(Path(__file__).with_name("mv_worker.py")), str(directory),
               "--size", size, "--steps", str(steps), "--views", views,
               "--seed", str(seed), "--strength", str(strength)]
        mm.unload_all_models()
        mm.soft_empty_cache()
        log = directory / "worker.log"
        with log.open("wb") as stream:
            proc = subprocess.Popen(cmd, cwd=root, stdout=stream, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                while proc.poll() is None:
                    mm.throw_exception_if_processing_interrupted()
                    time.sleep(.5)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait()
        if proc.returncode:
            raise RuntimeError(f"MV-Adapter ({proc.returncode}) {log}\n" +
                               log.read_text(encoding="utf-8", errors="replace")[-1400:])
        angles = [0, 270, 180, 90] if swap_profiles else [0, 90, 180, 270]
        metadata = json.loads((directory / "run.json").read_text())
        metadata["ordered_angles"] = angles
        (directory / "run.json").write_text(json.dumps(metadata, indent=2))
        frames = []
        for angle in angles:
            with Image.open(directory / f"angle_{angle:03}.png") as im:
                frames.append(tensor(im))
        return (torch.stack(frames),)


class SeneschalSheet:
    CATEGORY = "Seneschal"
    FUNCTION = "pack"
    RETURN_TYPES = ("IMAGE", "IMAGE")
    RETURN_NAMES = ("sheet_2x2", "four_pngs")

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"images": ("IMAGE",), "masks": ("MASK",)}}

    def pack(self, images, masks):
        if len(images) != 4 or len(masks) != 4:
            raise ValueError("Expected four views and four foreground masks")
        pairs = []
        for image, mask in zip(images, masks):
            im = pil(image)
            alpha = pil(mask).resize(im.size, Image.Resampling.BILINEAR)
            bbox = alpha.point(lambda a: 255 if a >= 127 else 0).getbbox()
            if not bbox:
                raise ValueError("Empty view mask")
            pairs.append((im.crop(bbox), alpha.crop(bbox)))
        # Use height as the common ruler, including for elongated subjects.
        ratios = [im.width / im.height for im, _ in pairs]
        height = round(1024 / (1.1 * max(1., *ratios)))
        frames = []
        for (im, alpha), ratio in zip(pairs, ratios):
            size = max(1, round(height*ratio)), height
            canvas = Image.new("RGB", (1024, 1024))
            canvas.paste(im.resize(size, Image.Resampling.LANCZOS),
                         ((1024-size[0])//2, (1024-height)//2),
                         alpha.resize(size, Image.Resampling.LANCZOS))
            frames.append(tensor(canvas))
        sheet = torch.cat([torch.cat(frames[:2], dim=1), torch.cat(frames[2:], dim=1)], dim=0)
        return sheet.unsqueeze(0), torch.stack(frames)


NODE_CLASS_MAPPINGS = {"SeneschalTurn": SeneschalTurn, "SeneschalSheet": SeneschalSheet}
NODE_DISPLAY_NAME_MAPPINGS = {"SeneschalTurn": "MV-Adapter · Поворот",
                              "SeneschalSheet": "Четыре вида · Единый масштаб"}
