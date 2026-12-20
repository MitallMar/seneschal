"""Build the local ComfyUI graphs and matching API prompts. No rendering."""
import argparse
import copy
import json
from pathlib import Path
import sys
import uuid
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pixal_orc"))
import workflow as orc

FRONT = "Seneschal/PixalOrc01/01_front.png"
MODEL = "flux-2-klein-4b-fp8.safetensors"
EDIT = ("Change only the background to plain white. Preserve the subject's exact silhouette, "
        "proportions, texture, original colors, lighting, orientation and framing.")
TEXT = ("Front view of a single weathered green orc head with broad pointed ears and two short "
        "ivory lower tusks, realistic game character sculpt, neutral expression, level camera, "
        "even lighting, white background, centered with margin. No text.")


class Graph:
    def __init__(self, port, name, scale):
        self.port = port
        self.name = name
        self.api = {}
        self.nodes = []
        self.edges = []
        self.scale = scale

    def add(self, kind, pos, title, dimensions, **kwargs):
        with urlopen(f"http://127.0.0.1:{self.port}/object_info/{kind}", timeout=15) as f:
            info = json.load(f)[kind]
        k = len(self.nodes)+1
        node = dict(id=k, type=kind, pos=pos, size=dimensions, title=title, order=k-1,
                    flags={}, mode=0, inputs=[], outputs=[], properties={"Node name for S&R": kind})
        api = {}
        values = {}
        for section in ("required", "optional"):
            for name in info["input_order"].get(section, []):
                if section == "optional" and name not in kwargs:
                    continue
                value = kwargs.pop(name)
                typ = info["input"][section][name][0]
                if isinstance(value, tuple):
                    j, slot = value
                    out = self.nodes[j-1]["outputs"][slot]
                    if kind == "ImageBlur" and typ == "COMFY_MATCHTYPE_V3":
                        typ = out["type"]
                        info["output"][0] = typ
                    if out["type"] != typ:
                        raise TypeError((kind, name, typ, out["type"]))
                    i = len(self.edges)+1
                    self.edges.append([i, j, slot, k, len(node["inputs"]), typ])
                    out["links"] = (out["links"] or []) + [i]
                    slot_info = dict(name=name, type=typ, link=i)
                    if typ == "STRING" or (typ == "INT" and name in ("width", "height")):
                        slot_info["widget"] = {"name": name}
                        values[name] = "" if typ == "STRING" else 1024
                    node["inputs"].append(slot_info)
                    api[name] = [str(j), slot]
                else:
                    values[name] = api[name] = value
                    if name == "noise_seed":
                        values["control_after_generate"] = "fixed"
                    if kind == "LoadImage":
                        values["upload"] = "image"
        if kwargs:
            raise ValueError(kwargs)
        for t, label in zip(info["output"], info["output_name"]):
            node["outputs"].append(dict(name=label, type=t, links=None))
        node.update(widgets_values=list(values.values()), widgets_values_named=values)
        self.api[str(k)] = dict(class_type=kind, inputs=api)
        self.nodes.append(node)
        return (k, 0)

    def finish(self):
        return dict(version=.4, id=str(uuid.uuid5(uuid.NAMESPACE_URL, "Seneschal/"+self.name)),
                    revision=0, nodes=self.nodes, links=self.edges, groups=[], config={},
                    extra={"ds": {"scale": self.scale, "offset": [50, 80]}},
                    last_node_id=len(self.nodes), last_link_id=len(self.edges)), self.api


def klein(port, name, edit, style=None):
    g = Graph(port, name, .65)
    a = g.add
    model = a("UNETLoader", [0, 0], "Klein 4B · FP8", [370, 88], unet_name=MODEL, weight_dtype="default")
    clip = a("CLIPLoader", [0, 150], "Qwen 3 · 4B", [370, 110],
             clip_name="qwen_3_4b.safetensors", type="flux2", device="default")
    vae = a("VAELoader", [0, 320], "FLUX.2 VAE", [370, 65], vae_name="flux2-vae.safetensors")
    if style:
        joined = a("StringConcatenate", [0, 488], "01   Предмет  +  манера «Устья»", [505, 399],
                   string_a=TEXT, string_b=style, delimiter=" ")
        cond = a("CLIPTextEncode", [565, 475], "02   Общий промпт", [275, 123],
                 clip=clip, text=joined)
    else:
        cond = a("CLIPTextEncode", [440, 0], "01   Задание художника", [415, 246],
                 clip=clip, text=EDIT if edit else TEXT)
    if edit:
        image = a("LoadImage", [0, 470], "02   Референс", [370, 412], image=FRONT)
        scaled = a("ImageScaleToTotalPixels", [440, 470], "Размер референса", [340, 112],
                   image=image, upscale_method="lanczos", megapixels=1., resolution_steps=16)
        ref = a("VAEEncode", [440, 654], "Кодирование", [310, 54], pixels=scaled, vae=vae)
        cond = a("ReferenceLatent", [440, 776], "Привязка к рисунку", [310, 56],
                 conditioning=cond, latent=ref)
        w, _ = a("GetImageSize", [440, 914], "Формат", [310, 94], image=scaled)
        width, height = (w, 0), (w, 1)
    else:
        width, height = 1024, 1024
    noise = a("RandomNoise", [920, 0], "Вариант · seed", [300, 88], noise_seed=42)
    zero = a("ConditioningZeroOut", [920, 155], "Без негатива", [300, 48], conditioning=cond)
    cfg = a("CFGGuider", [920, 270], "Управление", [300, 101],
            model=model, positive=cond, negative=zero, cfg=1.)
    sampler = a("KSamplerSelect", [920, 435], "Euler", [300, 60], sampler_name="euler")
    sigmas = a("Flux2Scheduler", [920, 565], "Четыре шага", [300, 114],
               width=width, height=height, steps=4)
    empty = a("EmptyFlux2LatentImage", [920, 760], "Формат кадра", [300, 110],
              width=width, height=height, batch_size=1)
    latent = a("SamplerCustomAdvanced", [1300, 0], "Рисунок", [385, 148],
               noise=noise, guider=cfg, sampler=sampler, sigmas=sigmas, latent_image=empty)
    out = a("VAEDecode", [1300, 225], "Декодирование", [385, 60], samples=latent, vae=vae)
    a("SaveImage", [1300, 363], "03   Отберите рисунок для MV", [470, 520],
      images=out, filename_prefix="Seneschal/Klein/"+("ustye" if style else "edit" if edit else "text"))
    return g.finish()


def multi(port, name, ref, subject):
    g = Graph(port, name, .73)
    a = g.add
    image = a("LoadImage", [0, 0], "01   Выбранный рисунок", [360, 424], image=ref)
    bg = a("LoadBackgroundRemovalModel", [0, 510], "BiRefNet", [360, 66],
           bg_removal_name="birefnet.safetensors")
    mask = a("RemoveBackground", [0, 660], "Силуэт", [360, 84],
             bg_removal_model=bg, image=image, resolution=1024)
    batch = a("SeneschalTurn", [430, 0], "02   Поворот · SDXL", [390, 350], image=image,
              mask=mask, subject=subject, seed=42, steps=30,
              size="768", views="6", strength=1., swap_profiles=False)
    masks = a("RemoveBackground", [430, 427], "Маски четырёх видов", [390, 90],
              bg_removal_model=bg, image=batch, resolution=1024)
    sheet = a("SeneschalSheet", [430, 600], "03   Единый масштаб", [390, 88],
              images=batch, masks=masks)
    a("SaveImage", [895, 0], "04   Анфас · нос влево / спина · нос вправо",
      [590, 685], images=sheet, filename_prefix="Seneschal/MV/Sheet")
    a("SaveImage", [1550, 0], "Отдельные PNG", [410, 500],
      images=(sheet[0], 1), filename_prefix="Seneschal/MV/views/View")
    compact = a("ImageScale", [895, 760], "Копия для осмотра", [320,140], image=sheet,
                upscale_method="lanczos", width=1024, height=1024, crop="disabled")
    a("SaveImage", [1550, 600], "Обзор 1024 · только для осмотра", [420,480],
      images=compact, filename_prefix="Seneschal/MV/Review")
    return g.finish()


def pixal(template, ref):
    orc.FOLDER = "Seneschal/MV"
    graph, api = orc.build(template, "pbr", 3)
    nodes = {n["id"]: n for n in graph["nodes"]}
    orig = {n["id"]: n for n in json.loads(template.read_text(encoding="utf-8"))["nodes"]}
    load = copy.deepcopy(orig[364])
    load.update(title="Лист MV · 2048 × 2048", pos=[-3020, 780], size=[452, 508],
                widgets_values=[ref, "image"], widgets_values_named={"image": ref, "upload": "image"})
    nodes[364] = load
    api["364"] = dict(class_type="LoadImage", inputs={"image": ref})
    for i, (k, save, _, title) in enumerate(orc.VIEWS):
        crop = copy.deepcopy(orig[k])
        box = dict(x=i%2*1024, y=i//2*1024, width=1024, height=1024)
        crop.update(pos=[-2490, 352+i*440], title=title, size=[295, 350],
                    widgets_values=[box, *box.values()], widgets_values_named=dict(crop_region=box, **box))
        nodes[k] = crop
        api[str(k)] = dict(class_type="ImageCropV2", inputs={"image":["364", 0], "crop_region":box})
        api[str(save)]["inputs"]["images"] = [str(k), 0]
    for k in (192, 193, 312, 348, 349, 350, 351, 352, 353):
        nodes.pop(k)
        api.pop(str(k))
    for k, label in [(372, "PBR"), (380, "Shape")]+[(s, f"views/{i+1}") for i, (_, s, _, _) in enumerate(orc.VIEWS)]:
        path = "3d/SeneschalMV/"+label
        nodes[k]["widgets_values"][0] = path
        nodes[k]["widgets_values_named"]["filename_prefix"] = path
        api[str(k)]["inputs"]["filename_prefix"] = path
    edges = []
    ordered = []
    seen = set()

    def visit(k):
        if k in seen:
            return
        seen.add(k)
        node = nodes[k]
        for j, slot in enumerate(node["inputs"]):
            if slot["link"] is None:
                continue
            origin, out = api[str(k)]["inputs"][slot["name"]]
            visit(int(origin))
            edge = len(edges)+1
            slot["link"] = edge
            edges.append([edge, int(origin), out, k, j, slot["type"]])
        node["order"] = len(ordered)
        ordered.append(node)
    for k in (380, 372):
        visit(k)
    assert set(nodes) == seen
    for n in ordered:
        for i, output in enumerate(n["outputs"]):
            output["links"] = [e[0] for e in edges if e[1:3] == [n["id"], i]] or None
    graph.update(nodes=ordered, links=edges, last_link_id=len(edges))
    return graph, api


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("template", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--port", type=int, default=8193)
    p.add_argument("--reference", default=FRONT)
    p.add_argument("--sheet", default="Seneschal/MV/control.png")
    p.add_argument("--example", type=Path, help="Directory with prompt.txt and subject.txt")
    args = p.parse_args()
    subject = "high quality"
    if args.example:
        TEXT = (args.example/"prompt.txt").read_text(encoding="utf-8-sig").strip()
        subject = (args.example/"subject.txt").read_text(encoding="utf-8-sig").strip()
    args.dest.mkdir(exist_ok=True, parents=True)
    tasks = [("01_Klein_Edit", klein(args.port, "edit", True)),
                       ("01_Klein_Text", klein(args.port, "text", False)),
                       ("02_MV_Adapter", multi(args.port, "turn", args.reference, subject)),
                       ("03_MV_Pixal3D", pixal(args.template, args.sheet))]
    if args.example and (args.example/"style.txt").exists():
        style = (args.example/"style.txt").read_text(encoding="utf-8-sig").strip()
        tasks.append(("01_Ustye_Style", klein(args.port, "style", False, style)))
    for name, pair in tasks:
        for suffix, obj in zip((".json", "_api.json"), pair):
            (args.dest/(name+suffix)).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
        print(name, len(pair[1]), "nodes")
