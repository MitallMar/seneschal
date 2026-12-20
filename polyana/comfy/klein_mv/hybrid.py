"""Build a native ComfyUI graph editing only the back quadrant of a packed MV sheet."""
from pathlib import Path
import argparse
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import Graph, MODEL
from check import verify

PROMPT = ("Repaint the entire interior of this round object as a smooth convex ivory dome, "
          "like the outside of an eggshell. Replace the three black dots, the central dimple "
          "and all circular grooves with uninterrupted blank ivory. Broad soft highlight upper left, "
          "warm shaded lower edge. Keep the amber shell on the upper right, exact outer contour, "
          "black background, framing and matte gouache brushwork.")


def make(port, ref, prefix, prompt, seed, slot="B", closed=True):
    index = "FLBR".index(slot)
    x,y = index%2*1024,index//2*1024
    g = Graph(port, "Hybrid/"+prefix, .46)
    a = g.add
    sheet = a("LoadImage", [0,0], "01   Лист MV · 2048 × 2048", [370,428], image=ref)
    back = a("ImageCrop", [0,500], "Ракурс "+slot, [370,145],
             image=sheet, width=1024, height=1024, x=x, y=y)
    model = a("UNETLoader", [450,0], "Klein 4B · FP8", [360,85], unet_name=MODEL, weight_dtype="default")
    clip = a("CLIPLoader", [450,160], "Qwen 3 · 4B", [360,110],
             clip_name="qwen_3_4b.safetensors", type="flux2", device="default")
    vae = a("VAELoader", [450,330], "FLUX.2", [360,65], vae_name="flux2-vae.safetensors")
    ref = a("VAEEncode", [450,490], "Исходный ракурс", [360,58], pixels=back, vae=vae)
    c = a("CLIPTextEncode", [880,0], "02   Правка ракурса", [445,280], clip=clip, text=prompt)
    pos = a("ReferenceLatent", [880,355], "Привязка к рисунку", [340,62], conditioning=c, latent=ref)
    neg = a("ConditioningZeroOut", [880,495], "CFG 1", [340,58], conditioning=pos)
    cfg = a("CFGGuider", [1390,0], "Управление", [290,120],
            model=model, positive=pos, negative=neg, cfg=1.)
    noise = a("RandomNoise", [1390,182], "Зерно", [290,89], noise_seed=seed)
    sampler = a("KSamplerSelect", [1390,337], "Метод", [290,62], sampler_name="euler")
    sigmas = a("Flux2Scheduler", [1390,466], "Шаги", [290,110], steps=4, width=1024, height=1024)
    blank = a("EmptyFlux2LatentImage", [1390,641], "Размер", [290,112], width=1024,height=1024,batch_size=1)
    sample = a("SamplerCustomAdvanced", [1740,0], "Правка", [310,152],
               noise=noise, guider=cfg, sampler=sampler, sigmas=sigmas, latent_image=blank)
    edit = a("VAEDecode", [1740,220], "Декодирование", [310,63], samples=sample, vae=vae)
    a("SaveImage", [2120,0], "Klein · до маски", [380,430], images=edit, filename_prefix=prefix+"/Raw")
    channel = a("ImageToMask", [0,765], "Светлый предмет на чёрном", [323,65], image=back,channel="red")
    mask = a("ThresholdMask", [420,765], "Контур исходника", [310,65], mask=channel,value=.135 if closed else .095)
    mask = a("GrowMask", [820,765], "Закрыть тёмные пятна", [325,92], mask=mask,expand=42 if closed else 1,tapered_corners=True)
    mask = a("GrowMask", [820,942], "Сохранить кромку", [325,92], mask=mask,expand=-58 if closed else -17,tapered_corners=True)
    mask = a("ImageBlur", [1210,950], "Мягкий переход", [295,100], image=mask,blur_radius=7,sigma=3.0)
    fixed = a("ImageCompositeMasked", [1730,850], "03   Вернуть контур MV", [320,160],
              destination=back,source=edit,x=0,y=0,resize_source=False,mask=mask)
    a("SaveImage", [2120,570], "Исправленный вид "+slot, [380,430], images=fixed,filename_prefix=prefix+("/Back" if slot=="B" else "/Edit"))
    result = a("ImageCompositeMasked", [2580,0], "04   Только ракурс "+slot, [410,157],
               destination=sheet,source=fixed,x=x,y=y,resize_source=False)
    a("SaveImage", [2580,230], "Лист для проверки · Pixal3D", [674,756],images=result,filename_prefix=prefix+"/Sheet")
    return g.finish()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("dest", type=Path)
    p.add_argument("--ref", default="Seneschal/MV/ustye_style/sheet.png")
    p.add_argument("--prefix", default="Seneschal/Hybrid")
    p.add_argument("--prompt", default=PROMPT)
    p.add_argument("--port", type=int, default=8193)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    pair = make(a.port,a.ref,a.prefix,a.prompt,a.seed)
    verify(*pair)
    a.dest.mkdir(exist_ok=True,parents=True)
    for suffix,data in zip(("", "_api"), pair):
        (a.dest/("02_MV_Klein_Back"+suffix+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
