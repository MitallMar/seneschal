"""One local inference per process. Exit releases CUDA even on a failed job."""
import json
import os
from pathlib import Path
import random
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
M = ROOT / "models"
S = ROOT / "src" / "seed"
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                  HF_HOME=str(ROOT/"cache/hf"), TORCH_HOME=str(ROOT/"cache/torch"),
                  NUMBA_CACHE_DIR=str(ROOT/"cache/numba"), MPLCONFIGDIR=str(ROOT/"cache/mpl"))
import numpy as np
import soundfile as sf
import torch

def synth(job, work):
    from voxcpm import VoxCPM
    model = VoxCPM(str(M/"VoxCPM2"), enable_denoiser=False, optimize=False, device="cuda")
    ref = work / "reference.wav"
    text = job["text"].strip()
    if not text:
        raise ValueError("Введите реплику")
    if job["description"].strip():
        text = f"({job['description'].strip()}){text}"
    wav = model.generate(text=text, reference_wav_path=str(ref) if ref.exists() else None,
                         cfg_value=job["guidance"], inference_timesteps=job["steps"],
                         normalize=False, denoise=False, max_len=900)
    return model.tts_model.sample_rate, wav

def local_model(repo_id, model_filename="pytorch_model.bin", config_filename=None):
    folders = {"Plachta/Seed-VC":"Seed-VC", "Plachta/ASTRAL-quantization":"astral",
               "lj1995/VoiceConversionWebUI":"rmvpe", "funasr/campplus":"campplus"}
    base = M / folders[repo_id]
    model = str(base / model_filename)
    return (model, str(base / config_filename)) if config_filename else model

def transfer(job, work):
    sys.path.insert(0, str(S))
    import hf_utils
    hf_utils.load_custom_model_from_hf = local_model
    source = str(work/"source.wav")
    ref = str(work/"reference.wav")
    if job["mode"] == "seed44":
        import inference
        import yaml
        paths = M / "Seed-VC"
        cfg = yaml.safe_load(next(paths.glob("config*44k.yml")).read_text(encoding="utf-8"))
        cfg["model_params"]["vocoder"]["name"] = (M/"bigvgan44").as_posix()
        cfg["model_params"]["speech_tokenizer"]["name"] = (M/"whisper-small").as_posix()
        config = work/"local.yml"
        config.write_text(yaml.safe_dump(cfg), encoding="utf-8")
        args = SimpleNamespace(source=source, target=ref, output=str(work), fp16=True,
            checkpoint=str(next(paths.glob("DiT*44k*_ema_v2.pth"))), config=str(config),
            f0_condition=True, auto_f0_adjust=job["auto_pitch"], semi_tone_shift=job["semitones"],
            length_adjust=1.0, diffusion_steps=job["steps"], inference_cfg_rate=job["guidance"])
        inference.main(args)
        samples, sr = sf.read(next(work.glob("vc_source_reference*.wav")), dtype="float32")
        return sr, samples
    if job["mode"] != "seed2":
        raise ValueError(job["mode"])
    from hydra.utils import instantiate
    from omegaconf import OmegaConf
    cfg = OmegaConf.load(S/"configs/v2/vc_wrapper.yaml")
    cfg.vocoder.pretrained_model_name_or_path = (M/"bigvgan22").as_posix()
    for extractor in (cfg.content_extractor_narrow, cfg.content_extractor_wide):
        extractor.tokenizer_name = (M/"whisper-small").as_posix()
        extractor.ssl_model_name = (M/"hubert").as_posix()
    vc = instantiate(cfg)
    vc.load_checkpoints()
    device = torch.device("cuda")
    vc.to(device).eval()
    vc.setup_ar_caches(max_batch_size=1, max_seq_len=4096, dtype=torch.float16, device=device)
    result = None
    for _, audio in vc.convert_voice_with_streaming(source_audio_path=source, target_audio_path=ref,
             diffusion_steps=job["steps"], length_adjust=1., intelligebility_cfg_rate=job["clarity"],
             similarity_cfg_rate=job["similarity"], convert_style=job["style"], top_p=.9,
             temperature=1., repetition_penalty=1., device=device, dtype=torch.float16, stream_output=True):
        if audio is not None:
            result = audio
    if result is None:
        raise RuntimeError("Seed-VC V2 не вернул звук")
    return result

def main(work):
    job = json.loads((work/"job.json").read_text(encoding="utf-8"))
    start = time.monotonic()
    torch.set_num_threads(4)
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA недоступна")
    seed = job["seed"]
    torch.manual_seed(seed)
    random.seed(seed)
    np.random.seed(seed)
    with torch.no_grad():
        sr, samples = (synth if job["mode"]=="vox" else transfer)(job,work)
    wav = np.asarray(samples,dtype=np.float32).reshape(-1)
    if wav.size < sr * .2 or not np.isfinite(wav).all() or np.max(np.abs(wav)) < .001:
        raise ValueError("Пустой или повреждённый результат")
    peak = float(np.max(np.abs(wav)))
    wav *= min(1.,.945/peak)
    sf.write(work/"result.wav",wav,sr,subtype="FLOAT")
    print(json.dumps(dict(mode=job["mode"], sr=sr, seconds=round(wav.size/sr,3),
        peak_before=peak, runtime=round(time.monotonic()-start,2),
        cuda_peak_mib=round(torch.cuda.max_memory_allocated()/2**20))))

if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
