"""Adapt ComfyUI's installed Pixal3D multiview template. No custom nodes."""
import argparse
import copy
import json
import shutil
import uuid
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

VIEWS = [
    (338, 340, "01_front.png", "01   Анфас"),
    (341, 344, "02_nose_left.png", "02   Нос влево"),
    (342, 343, "03_back.png", "03   Затылок"),
    (345, 346, "04_nose_right.png", "04   Нос вправо"),
]
FOLDER = "Seneschal/PixalOrc01"


def build(template, mode, fov=20):
    w = json.loads(template.read_text(encoding="utf-8"))
    nodes = {n["id"]: n for n in w["nodes"]}
    links = {e[0]: e for e in w["links"]}
    assert nodes[324]["type"] == "Pixal3DMultiViewConditioning"
    assert nodes[92]["type"] == "VaeDecodeShapeTrellis"

    def set_value(k, name, value):
        n = nodes[k]
        named = n["widgets_values_named"]
        i = list(named).index(name)
        assert named[name] == n["widgets_values"][i]
        named[name] = n["widgets_values"][i] = value

    for row, (idx, save, name, title) in enumerate(VIEWS):
        n = copy.deepcopy(nodes[364])
        n.update(id=idx, pos=[-3020, 360 + 440 * row], size=[350, 362], title=title)
        nodes[idx] = n
        set_value(idx, "image", f"{FOLDER}/{name}")
        set_value(save, "filename_prefix", f"3d/PixalOrc01/views/{name[:-4]}")
        nodes[save]["size"] = [275, 348]
    set_value(94, "target_resolution", 1024)
    set_value(324, "fov", fov)
    set_value(288, "value", 2048)
    set_value(186, "target_face_count", 240000)
    set_value(241, "resolution", 640)
    set_value(241, "smooth_iters", 6)
    set_value(372, "filename_prefix", "3d/PixalOrc01/Orc_PBR")
    nodes[372]["properties"].pop("Last Time Model File", None)
    nodes[372]["title"] = "GLB   ·   UV и материалы"
    nodes[324]["title"] = "Четыре вида   ·   шаг 90°"
    nodes[380] = dict(id=380, type="SaveGLB", pos=[190, 1950], size=[360, 90],
                      flags={}, order=100, mode=0, title="GLB   ·   исходная геометрия",
                      inputs=[dict(name="mesh", type="MESH", link=1443)], outputs=[],
                      properties={"Node name for S&R": "SaveGLB"},
                      widgets_values=["3d/PixalOrc01/Orc_Shape"],
                      widgets_values_named={"filename_prefix": "3d/PixalOrc01/Orc_Shape"})
    links[1443] = [1443, 92, 0, 380, 0, "MESH"]
    roots = {"views": [340, 344, 343, 346], "shape": [380], "pbr": [380, 372]}[mode]
    prompt = {}
    kept = {}

    def visit(k):
        if str(k) in prompt:
            return
        n = nodes[k]
        inputs = {a: b for a, b in n.get("widgets_values_named", {}).items()
                  if a not in ("upload", "control_after_generate", "fixed")}
        for slot, i in enumerate(n["inputs"]):
            if i["link"] is None:
                continue
            edge = links[i["link"]]
            assert edge[3:5] == [k, slot]
            visit(edge[1])
            kept[edge[0]] = edge
            inputs[i["name"]] = [str(edge[1]), edge[2]]
        n["order"] = len(prompt)
        prompt[str(k)] = dict(class_type=n["type"], inputs=inputs)

    for root in roots:
        visit(root)
    w["nodes"] = [nodes[int(k)] for k in prompt]
    w["links"] = list(kept.values())
    for n in w["nodes"]:
        for slot, output in enumerate(n["outputs"]):
            output["links"] = [e[0] for e in w["links"] if e[1:3] == [n["id"], slot]] or None
    w.update(id=str(uuid.uuid5(uuid.NAMESPACE_URL, FOLDER + "/" + mode)), last_node_id=380, last_link_id=1443)
    w["extra"]["ds"] = {"scale": 0.46, "offset": [3140, 10]}
    titles = ["Структура", "Форма", "Текстура", "Обработка сетки", "Запекание карт",
              "Цвет вершин", "Камеры", "Четыре исходных изображения", "Модели"]
    for g, title in zip(w["groups"], titles, strict=True):
        g["title"] = title
    w["groups"][7]["bounding"] = [-3060, 290, 1350, 1840]
    w["groups"] = [g for j, g in enumerate(w["groups"])
                   if j in ([7] if mode == "views" else [0, 1, 6, 7, 8] if mode == "shape" else [0,1,2,3,4,6,7,8])]
    return w, prompt


def main():
    p = argparse.ArgumentParser()
    p.add_argument("template", type=Path)
    p.add_argument("input_dir", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--refs", type=Path, default=Path("Ork"))
    p.add_argument("--mode", choices=["views", "shape", "pbr"], default="pbr")
    p.add_argument("--submit", type=int, help="Local ComfyUI port")
    p.add_argument("--fov", type=float, default=20)
    a = p.parse_args()
    w, prompt = build(a.template, a.mode, a.fov)
    images = a.input_dir / FOLDER
    images.mkdir(parents=True, exist_ok=True)
    for _, _, name, _ in VIEWS:
        if not (images / name).exists():
            shutil.copyfile(a.refs / name, images / name)
        if (images / name).read_bytes() != (a.refs / name).read_bytes():
            raise ValueError(f"Different image already present: {name}")
    a.dest.mkdir(parents=True, exist_ok=True)
    for suffix, obj in (("", w), ("_api", prompt)):
        file = a.dest / f"PixalOrc_{a.mode}{suffix}.json"
        file.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(a.mode, len(prompt), "nodes", len(w["links"]), "links")
    if a.submit:
        payload = {"prompt": prompt, "extra_data": {"extra_pnginfo": {"workflow": w}}}
        req = Request(f"http://127.0.0.1:{a.submit}/prompt", json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
        try:
            with urlopen(req, timeout=30) as resp:
                print(resp.read().decode())
        except HTTPError as exc:
            print(exc.read().decode()[:2500])
            raise


if __name__ == "__main__":
    main()
