"""ComfyUI nodes for the local voice workspace. No Comfy Desktop plug-in dependencies."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

import folder_paths
import numpy as np
import soundfile as sf
import torch

ROOT = Path(__file__).resolve().parents[2]
SEED = ("INT", {"default":12345, "min":0, "max":4294967295})
STEPS = ("INT", {"default":30, "min":4, "max":100})
CFG = ("FLOAT", {"default":0.7, "min":0., "max":1.5, "step":.05})
TEXT = "Подожди… Ты правда веришь, что я всё забыла? Посмотри на меня. Я помню."

def unpack(audio):
    data = audio["waveform"]
    if data.shape[0] != 1:
        raise ValueError("Нужен один дубль")
    wav = data[0].detach().float().cpu().mean(dim=0).numpy()
    if not np.isfinite(wav).all() or np.max(np.abs(wav)) < .001:
        raise ValueError("Проверьте входной звук")
    return wav, int(audio["sample_rate"])

def run(mode, source=None, reference=None, **options):
    with tempfile.TemporaryDirectory(dir=ROOT/"cache") as tmp:
        path = Path(tmp)
        for key, audio, limit in [("source",source,60),("reference",reference,20)]:
            if audio is None:
                continue
            wav, rate = unpack(audio)
            if not .5 <= len(wav)/rate <= limit:
                raise ValueError(f"{key} — от 0,5 до {limit} секунд")
            sf.write(path/(key+".wav"), wav, rate, subtype="FLOAT")
        (path/"job.json").write_text(json.dumps(dict(mode=mode, **options)),encoding="utf-8")
        log = ROOT/"logs"/(datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f_")+mode+".log")
        print(f"Anna Voice / {mode} / {log}", flush=True)
        with log.open("wb") as stream:
            result = subprocess.run([sys.executable,str(ROOT/"tools/worker.py"),str(path)],
                stdout=stream,stderr=subprocess.STDOUT,cwd=path,timeout=900,
                env={**os.environ,"PYTHONUTF8":"1","PYTHONNOUSERSITE":"1"})
        if result.returncode:
            raise RuntimeError(f"{log}\n"+log.read_text(encoding="utf-8",errors="replace")[-1400:])
        audio, sr = sf.read(path/"result.wav",dtype="float32")
        return ({"waveform":torch.from_numpy(audio)[None,None,:],"sample_rate":sr},)

class Voice:
    CATEGORY = "Anna / Voice"
    RETURN_TYPES = ("AUDIO",)
    FUNCTION = "process"

class Vox(Voice):
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{
            "text":("STRING",{"default":TEXT,"multiline":True}),
            "description":("STRING",{"default":"A young adult woman, warm and clear voice, natural conversational Russian","multiline":True}),
            "steps":("INT",{"default":12,"min":4,"max":60}),
            "guidance":("FLOAT",{"default":2.,"min":1.,"max":4.,"step":.1}),
            "seed":SEED}, "optional":{"reference":("AUDIO",)}}
    def process(self,**kwargs):
        return run("vox",**kwargs)

class Seed44(Voice):
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"source":("AUDIO",),"reference":("AUDIO",),"steps":STEPS,
            "guidance":CFG,"auto_pitch":("BOOLEAN",{"default":True}),
            "semitones":("INT",{"default":0,"min":-12,"max":12}),"seed":SEED}}
    def process(self,**kwargs):
        return run("seed44",**kwargs)

class Seed2(Voice):
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"source":("AUDIO",),"reference":("AUDIO",),"steps":STEPS,
            "clarity":CFG,"similarity":CFG,"style":("BOOLEAN",{"default":False}),"seed":SEED}}
    def process(self,**kwargs):
        return run("seed2",**kwargs)

class Export:
    CATEGORY = Voice.CATEGORY
    OUTPUT_NODE = True
    RETURN_TYPES = ()
    FUNCTION = "save"
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{"audio":("AUDIO",),"group":(["Design","Reference","Seed44","SeedV2","Test"],)}}
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")
    def save(self,audio,group):
        data,rate=unpack(audio)
        stem = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_")+uuid.uuid4().hex[:6]
        base = Path(folder_paths.get_output_directory())
        dest = base/group
        if dest.resolve().parent != base.resolve():
            raise ValueError(group)
        dest.mkdir(exist_ok=True,parents=True)
        name = f"{group}_{stem}.wav"
        sf.write(dest/name,data,rate,subtype="PCM_16")
        return {"ui":{"audio":[{"filename":name,"subfolder":group,"type":"output"}]}}

NODE_CLASS_MAPPINGS = {"AnnaVoxCPM2":Vox,"AnnaSeed44":Seed44,"AnnaSeedV2":Seed2,"AnnaWAV":Export}
NODE_DISPLAY_NAME_MAPPINGS = {"AnnaVoxCPM2":"VoxCPM2 · Русская речь","AnnaSeed44":"Seed-VC · 44,1 кГц",
                              "AnnaSeedV2":"Seed-VC V2 · 22,05 кГц","AnnaWAV":"WAV · моно PCM 16 бит"}
