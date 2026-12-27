"""Run official ComfyUI nodes offline without starting a server."""

import os
import sys
import hashlib
from pathlib import Path

EXPECTED = {
    "diffusion_models/wan2.1_vace_1.3B_fp16.safetensors": "640ccc0577e6a5d4bb15cd91b11b699ef914fc55f126c5a1c544e152130784f2",
    "text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors": "c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68",
    "vae/wan_2.1_vae.safetensors": "2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b",
}

FUN = {
    "diffusion_models/wan2.2_fun_control_5B_bf16.safetensors": "ace4718a7c87ee3e5606a68ab79142c4395e81aece76b8120bc886f0fbbe1d16",
    "text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors": EXPECTED[
        "text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"
    ],
    "vae/wan2.2_vae.safetensors": "e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156",
}


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(root):
    for k, h in EXPECTED.items():
        p = root / "weights/split_files" / k
        assert p.is_file() and sha(p) == h, k
        print("SHA_OK", p.name, p.stat().st_size, flush=True)


def setup(root, comfy_root):
    home = root / "runtime"
    for sub in ("user", "temp", "in", "out", "hf", "torch"):
        (home / sub).mkdir(parents=True, exist_ok=True)
    os.environ.update(
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
        HF_HOME=str(home / "hf"),
        TORCH_HOME=str(home / "torch"),
        TEMP=str(home / "temp"),
        TMP=str(home / "temp"),
        OMP_NUM_THREADS="2",
        OPENBLAS_NUM_THREADS="1",
    )
    os.chdir(home)
    sys.path.insert(0, str(comfy_root))
    sys.argv = [
        "local.py",
        "--base-directory",
        str(home),
        "--disable-all-custom-nodes",
        "--disable-partner-nodes",
        "--disable-auto-launch",
        "--reserve-vram",
        "2",
    ]
    import comfy.options

    comfy.options.enable_args_parsing()
    import folder_paths

    folder_paths.set_input_directory(str(home / "in"))
    folder_paths.set_output_directory(str(home / "out"))
    folder_paths.set_temp_directory(str(home / "temp"))
    for name in ("diffusion_models", "text_encoders", "vae"):
        folder_paths.add_model_folder_path(name, str(root / "weights/split_files" / name), is_default=True)
    import torch
    import nodes
    import comfyui_version
    from comfy_extras.nodes_wan import WanVaceToVideo, TrimVideoLatent
    from comfy_extras.nodes_model_advanced import ModelSamplingSD3

    print(
        "READY",
        comfyui_version.__version__,
        torch.__version__,
        torch.cuda.get_device_name(),
        torch.cuda.mem_get_info()[0] // 2**20,
        "MiB free",
        flush=True,
    )
    import comfy.model_management as mm

    print("BASE", folder_paths.base_path, flush=True)
    assert Path(folder_paths.base_path).resolve() == home.resolve()
    return nodes, ModelSamplingSD3, WanVaceToVideo, TrimVideoLatent, torch, mm


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "verify":
        verify(root)
    else:
        setup(root, Path(sys.argv[2]).resolve())
