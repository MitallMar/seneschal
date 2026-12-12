"""Measure synthetic checks. Russian ASR is a diagnostic, not listening approval."""
import json
from pathlib import Path
import re
import os

root=Path(__file__).resolve().parents[1]
os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_HOME=str(root/"cache/hf"),
                  NUMBA_CACHE_DIR=str(root/"cache/numba"))
import numpy as np
import librosa
import torch
import soundfile as sf
from transformers import WhisperProcessor, WhisperForConditionalGeneration
from workflows import speech,reference

def norm(text):
    return re.findall(r"[а-яa-z0-9]+",text.lower().replace("ё","е"))
def edits(a,b):
    v=list(range(len(b)+1))
    for i,x in enumerate(a):
        row=[i+1]
        for j,y in enumerate(b):
            row.append(min(row[-1]+1,v[j+1]+1,v[j]+int(x!=y)))
        v=row
    return v[-1]

def stats(path):
    data,sr=sf.read(path,dtype="float32")
    assert data.ndim==1 and np.isfinite(data).all() and len(data)>sr*.5
    wav=librosa.resample(data,orig_sr=sr,target_sr=16000)
    levels=librosa.feature.rms(y=wav,frame_length=480,hop_length=160)[0]
    envelope=np.clip(20*np.log10(np.maximum(levels/levels.max(),1e-6)),-35,0)
    envelopes[path.stem]=envelope
    inputs=proc(wav,sampling_rate=16000,return_tensors="pt",return_attention_mask=True)
    with torch.inference_mode():
        ids=asr.generate(inputs.input_features.to("cuda",dtype=torch.float16),
            attention_mask=inputs.attention_mask.to("cuda"),language="ru",task="transcribe",max_new_tokens=160)
    text=proc.batch_decode(ids,skip_special_tokens=True)[0].strip()
    expected=reference if path.stem in ("01","reference") else speech
    f0, voiced, _=librosa.pyin(wav,fmin=65,fmax=430,sr=16000,frame_length=2048,hop_length=160)
    return dict(sr=sr,seconds=round(len(data)/sr,3),peak_dBFS=round(float(20*np.log10(abs(data).max())),2),
                clipped=int(np.sum(abs(data)>=.9999)),median_F0=round(float(np.median(f0[voiced])),1) if voiced.any() else None,
                asr=text,word_edits=edits(norm(expected),norm(text)),words=len(norm(expected)))

if __name__=="__main__":
    torch.set_num_threads(4)
    model=root/"models/whisper-small"
    proc=WhisperProcessor.from_pretrained(model,local_files_only=True)
    asr=WhisperForConditionalGeneration.from_pretrained(model,local_files_only=True,
        dtype=torch.float16).to("cuda").eval()
    results={}
    envelopes={}
    for path in sorted((root/"samples").glob("*.wav")):
        result=stats(path)
        results[path.stem]=result
        print(path.name,json.dumps(result,ensure_ascii=False),flush=True)
    if "source" in results:
        for k in ["03","04","style","03_16k","04_16k"]:
            if k in results:
                results[k]["delta_ms"]=round((results[k]["seconds"]-results["source"]["seconds"])*1000)
                a,b=envelopes["source"],envelopes[k]
                size=min(len(a),len(b))
                results[k]["energy_corr"]=round(float(np.corrcoef(a[:size],b[:size])[0,1]),3)
                results[k]["pause_agreement_pct"]=round(100*float(np.mean((a[:size]<-25)==(b[:size]<-25))),1)
    (root/"tests/quality.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
