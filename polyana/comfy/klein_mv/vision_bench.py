"""One local model per process, same original PNGs, 20 independent prompts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import vision_test as baseline
import pynvml as nv
from PIL import Image

os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", TOKENIZERS_PARALLELISM="false",
                  USE_HUB_KERNELS="NO", HF_HUB_DISABLE_PROGRESS_BARS="1")
GROUPS = {"vision01":"ACBDEF", "guided01":"ABCDEGH", "crop01":"ABCDEGH"}


def jobs(folder,split=False):
    if split:
        for key in "ABCDEFGH":
            question = (baseline.CROP if key!="F" else
                        "Describe this head only as seen here. State viewing direction, visible tusks, ears, eyes and any repeated facial features. Use 55 words or fewer.")
            for slot in ("front","left","back","right"):
                yield key+"_"+slot,folder/(key+".png"),question
        return
    for group, keys in GROUPS.items():
        for key in keys:
            name = key+("_back" if group=="crop01" else "")+".png"
            prompt = (baseline.CROP if group=="crop01" else baseline.BRIEF if group=="guided01"
                      else baseline.ORC if key=="F" else baseline.TASK)
            yield group+"_"+key, folder/name, prompt


class Probe:
    def __init__(self):
        nv.nvmlInit()
        self.gpu=nv.nvmlDeviceGetHandleByIndex(0)
        self.samples=[]
        self.stop=threading.Event()
        self.thread=threading.Thread(target=self.sample, daemon=True)
        self.thread.start()

    def used(self):
        return round(nv.nvmlDeviceGetMemoryInfo(self.gpu).used/2**20,1)

    def sample(self):
        while not self.stop.wait(.05):
            self.samples.append(self.used())

    def start(self):
        self.samples=[self.used()]
        self.t=time.perf_counter()

    def result(self):
        return dict(start_mib=self.samples[0],gpu_peak_mib=max(self.samples+[self.used()]),
                    end_mib=self.used(),seconds=round(time.perf_counter()-self.t,3))

    def close(self):
        self.stop.set()
        self.thread.join()
        nv.nvmlShutdown()


def save(p, data):
    with p.open('x',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)


def main(a, custom_jobs=None):
    s=Probe()
    a.dest.mkdir(parents=True,exist_ok=False)
    s.start()
    local=a.model is not None
    if local:
        import torch
        import transformers
        from transformers import AutoProcessor,AutoModelForImageTextToText
        torch.manual_seed(42)
        torch.cuda.reset_peak_memory_stats()
        processor=AutoProcessor.from_pretrained(a.model,local_files_only=True,max_crops=a.max_crops)
        assert processor.image_processor.max_crops == a.max_crops
        model=AutoModelForImageTextToText.from_pretrained(a.model,local_files_only=True,
                use_safetensors=True,dtype=torch.bfloat16,device_map={"":"cuda:0"},use_kernels=False).eval()
        assert {x.device.type for x in model.parameters()}=={"cuda"}
        torch.cuda.synchronize()
        data=s.result()
        data.update(model=type(model).__name__,torch=torch.__version__,transformers=transformers.__version__,max_crops=a.max_crops,
                    device=torch.cuda.get_device_name(),params=sum(x.numel() for x in model.parameters()),
                    param_bytes=sum(x.numel()*x.element_size() for x in model.parameters()),
                    allocated_mib=round(torch.cuda.memory_allocated()/2**20,2),
                    peak_allocated_mib=round(torch.cuda.max_memory_allocated()/2**20,2),
                    peak_reserved_mib=round(torch.cuda.max_memory_reserved()/2**20,2))
        save(a.dest/'load.json',data)
        print(data,flush=True)
    for label,path,prompt in (custom_jobs if custom_jobs is not None else jobs(a.images,a.split)):
        if a.only and label not in a.only: continue
        row=dict(label=label,png_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                 prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest())
        if local:
            torch.cuda.reset_peak_memory_stats()
            s.start()
            with Image.open(path) as im:
                image=im.convert("RGB")
            if a.split:
                assert image.size==(1024,1024)
                key,slot=label.split("_")
                i=("front","left","back","right").index(slot)
                x,y=512*(i%2),512*(i//2)
                image=image.crop((x,y,x+512,y+512))
                row["crop_sha256"]=hashlib.sha256(image.tobytes()).hexdigest()
                if key!="F" and slot=="back":
                    with Image.open(a.images/(key+"_back.png")) as old:
                        assert old.convert("RGB").tobytes()==image.tobytes()
            msg=[{"role":"user","content":[{"type":"image","image":image},{"type":"text","text":prompt}]}]
            with torch.inference_mode():
                inputs=processor.apply_chat_template(msg,add_generation_prompt=True,tokenize=True,
                            return_dict=True,return_tensors="pt",processor_kwargs={"return_metadata":True})
                inputs.pop("video_metadata",None)
                inputs=inputs.to(model.device)
                out=model.generate(**inputs,max_new_tokens=200,do_sample=False,return_dict_in_generate=True)
                ids=out.sequences[0,inputs["input_ids"].shape[1]:]
                answer=processor.decode(ids,skip_special_tokens=True)
                row.update(generated=len(ids),prompt_tokens=inputs["input_ids"].shape[1])
                del out,ids,inputs
            torch.cuda.synchronize()
            row.update(peak_allocated_mib=round(torch.cuda.max_memory_allocated()/2**20,2),
                       peak_reserved_mib=round(torch.cuda.max_memory_reserved()/2**20,2))
        else:
            q=baseline.api("queue")
            if q["queue_running"] or q["queue_pending"]: raise RuntimeError("Busy ComfyUI")
            s.start()
            answer=baseline.run("Seneschal/Vision01/"+path.name,prompt)["answer"]["text"][0]
            if a.release:
                q=baseline.api("queue")
                if q["queue_running"] or q["queue_pending"]: raise RuntimeError("Busy ComfyUI")
                import urllib.request
                req=urllib.request.Request("http://127.0.0.1:8193/free",
                    b'{"unload_models":true,"free_memory":true}',{"Content-Type":"application/json"})
                with urllib.request.urlopen(req,timeout=10): pass
                time.sleep(.5)
        row.update(**s.result(),answer=answer)
        save(a.dest/(label+".json"),row)
        print(label,row["seconds"],row["gpu_peak_mib"],flush=True)
    s.close()


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("images",type=Path)
    p.add_argument("dest",type=Path)
    p.add_argument("--model",type=Path,help="Local Molmo folder. Omit for local ComfyUI Qwen.")
    p.add_argument("--max-crops",type=int,default=8)
    p.add_argument("--only",nargs="+")
    p.add_argument("--split",action="store_true",help="Independent 512 px view descriptions")
    p.add_argument("--release",action="store_true",help="Only on a dedicated, idle ComfyUI instance")
    main(p.parse_args())
