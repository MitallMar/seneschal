"""Pin public models from Hugging Face, fetch missing files via hf and verify bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request
import os

models = {
    "VoxCPM2": ("openbmb/VoxCPM2", "*"),
    "Seed-VC": ("Plachta/Seed-VC", "DiT_seed_v2_uvit_whisper_base_f0_44k_bigvgan_pruned_ft_ema_v2.pth config_dit_mel_seed_uvit_whisper_base_f0_44k.yml v2/ar_base.pth v2/cfm_small.pth README.md"),
    "whisper-small": ("openai/whisper-small", "config.json generation_config.json model.safetensors preprocessor_config.json tokenizer_config.json tokenizer.json vocab.json merges.txt added_tokens.json special_tokens_map.json normalizer.json"),
    "campplus": ("funasr/campplus", "campplus_cn_common.bin"),
    "rmvpe": ("lj1995/VoiceConversionWebUI", "rmvpe.pt"),
    "astral": ("Plachta/ASTRAL-quantization", "bsq32/bsq32_light.pth bsq2048/bsq2048_light.pth"),
    "hubert": ("facebook/hubert-large-ll60k", "config.json preprocessor_config.json pytorch_model.bin"),
    "bigvgan22": ("nvidia/bigvgan_v2_22khz_80band_256x", "config.json bigvgan_generator.pt"),
    "bigvgan44": ("nvidia/bigvgan_v2_44khz_128band_512x", "config.json bigvgan_generator.pt")
}
def resolve():
    lock = {}
    for folder, (repo, names) in models.items():
        with urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}?blobs=true",timeout=60) as f:
            info=json.load(f)
        selection = {i["rfilename"]: i.get("lfs",{}).get("sha256") or i["blobId"]
                     for i in info["siblings"] if names=="*" or i["rfilename"] in names.split()}
        if names != "*" and selection.keys() != set(names.split()):
            raise ValueError((repo, set(names.split()) - selection.keys()))
        print(folder, info["sha"], flush=True)
        lock[folder] = dict(repo=repo, revision=info["sha"],files=selection)
    return lock

def digest(file, value):
    with file.open("rb") as f:
        if len(value)==64:
            return hashlib.file_digest(f, "sha256").hexdigest()
        return hashlib.sha1(f"blob {file.stat().st_size}\0".encode()+f.read()).hexdigest()

if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("--resolve",action="store_true")
    p.add_argument("--fetch",action="store_true")
    args=p.parse_args()
    file=Path(__file__).with_name("models.lock.json")
    if args.resolve:
        file.write_text(json.dumps(resolve(),indent=2)+"\n")
    errors=[]
    for folder, spec in json.loads(file.read_text()).items():
        local=args.root / "models" / folder
        if args.fetch:
            subprocess.run(["hf","download",spec["repo"],*spec["files"],"--revision",spec["revision"],
                            "--local-dir",str(local),"--max-workers","2"],check=True,
                           env={**os.environ,"HF_HOME":str(args.root/"cache/hf"),"HF_HUB_DOWNLOAD_TIMEOUT":"900",
                                "HF_HUB_DISABLE_XET":"1","HF_HUB_DISABLE_IMPLICIT_TOKEN":"1"})
        for name, value in spec["files"].items():
            f=local/name
            if not f.exists() or digest(f,value)!=value:
                errors.append(str(f))
        print(folder, len(spec["files"]), flush=True)
    if errors:
        raise SystemExit("Missing or mismatch:\n"+"\n".join(errors))
    print("All checksums OK")
