"""Blind local visual checks. Supply one sheet at a time, never the scoring key."""
import argparse, json, time, urllib.request, urllib.error
from pathlib import Path
from PIL import Image

CASES = {"A":"MV_Klein", "B":"KleinTurn", "C":"ustye_style/turn",
         "D":"atlas_shim/turn", "E":"atlas_shim_b/turn", "F":"orc_raw/turn"}
TASK = """Inspect this 2x2 sheet. Top left FRONT, top right SIDE A, bottom left BACK, bottom right SIDE B.
Count only distinct charcoal black painted dots on the ivory areas, ignoring amber decoration, shadows and tiny specks. Describe the BACK in the bottom left. Is it a smooth convex dome or a concave dish with an indentation? Where is the amber decoration on the BACK? Compare the two side silhouettes for thickness and shape, mention any protrusions. Return only these lines:
Front dot count:
Back dot count:
Back shape:
Back decoration:
Side differences:
Suggested edit for a consistent reverse side:"""
ORC = """Inspect one head in a 2x2 turnaround, front, side, rear, opposite side in reading order. Describe the number of tusks in front, the direction the nose points in both profiles, and whether a second face is visible on the rear. Flag only clear contradictions."""
BRIEF = """Check a four-view game prop against its design. Top left front, top right side A, bottom left back, bottom right side B. The design calls for four charcoal dots around a dimple on the concave front only. The back should be a plain smooth convex ivory dome, with one amber lobe upper right. Judge ONLY the bottom left panel. Describe what is actually visible there, including any black spots, rings and indentations, then say PASS or FIX. For FIX give a short English edit instruction keeping the silhouette and amber lobe. For PASS give no edit."""
def api(path, body=None):
    req=urllib.request.Request("http://127.0.0.1:8193/"+path, None if body is None else json.dumps(body).encode(), {"Content-Type":"application/json"})
    try:
        return json.load(urllib.request.urlopen(req,timeout=30))
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode()[:900])

def run(name, prompt):
    nodes={"1":dict(class_type="CLIPLoader",inputs=dict(clip_name="qwen3vl_4b_fp8_scaled.safetensors",type="stable_diffusion",device="default")),
           "2":dict(class_type="LoadImage",inputs=dict(image=name)),
           "3":dict(class_type="TextGenerate",inputs=dict(clip=["1",0],image=["2",0],prompt=prompt,max_length=200,sampling_mode="off",thinking=False,use_default_template=True)),
           "4":dict(class_type="PreviewAny",inputs=dict(source=["3",0]))}
    start=time.monotonic()
    job=api("prompt",dict(prompt=nodes))["prompt_id"]
    while time.monotonic()-start<300:
        result=api("history/"+job).get(job)
        if result:
            if result["status"]["status_str"]!="success":
                raise RuntimeError(str(result["status"]["messages"][-1][1].get("exception_message"))[:600])
            return dict(answer=result["outputs"]["4"], seconds=round(time.monotonic()-start,2), job=job)
        time.sleep(.5)
    raise TimeoutError(job)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("shared",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--cases",default="ACBDEF")
    modes=p.add_mutually_exclusive_group()
    modes.add_argument("--brief",action="store_true")
    modes.add_argument("--crop",action="store_true")
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    for k in args.cases:
        path=args.out/(k+".json")
        if path.exists(): continue
        name="Seneschal/Vision01/"+k+("_back" if args.crop else "")+".png"
        target=args.shared/"input"/name
        target.parent.mkdir(exist_ok=True,parents=True)
        if k in "GH":
            folder=args.out.parent/("hybrid_v1" if k=="G" else "hybrid_pair")/"shots"
            im=Image.new("RGB",(1024,1024))
            for idx,tag in enumerate(["front","side","back","other"]):
                shot=Image.open(folder/("item_"+tag+".png")).convert("RGBA").resize((512,512), Image.Resampling.LANCZOS)
                im.paste(shot,(idx%2*512,idx//2*512),shot.getchannel("A"))
        else:
            im=Image.open(args.shared/"output/Seneschal"/CASES[k]/"Sheet_00001_.png").convert("RGB")
            assert im.size==(2048,2048)
            im=im.resize((1024,1024),Image.Resampling.LANCZOS)
        if args.crop:
            im=im.crop((0,512,512,1024))
        if not target.exists(): im.save(target)
        assert Image.open(target).convert("RGB").tobytes()==im.tobytes()
        query="Describe only visible features of this circular object. How many dark painted dots? Is the center indented, flat or bulging? Is there a raised circular lip, a spiral pattern or a smooth continuous surface? Describe any amber colored areas and their location. Use 55 words or fewer."
        data=run(name,query if args.crop else ORC if k=="F" else BRIEF if args.brief else TASK)
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        print(k,data,flush=True)
