"""One isolated process for Wan 2.2 Fun. Read-only access to the three old weights."""
import sys
import argparse
import time
import json
import gc
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parent/"mocap03"))
from runtime import setup, FUN, sha

TEXT=("Three synchronized camera views of the same low polygon shore crab in a wide three panel strip. "
      "A flat sage green shell, four coral and orange legs and one orange scoop claw on its right, "
      "four blue legs and a small cyan claw on its left. The orange claw lifts, makes a smooth sweep "
      "and settles back. The crab stands still, all eight feet stay planted. "
      "Left panel front view, middle panel right side, last panel high rear view. "
      "Same timing, same colours in all three views. Technical motion study, vivid flat shaded shapes, "
      "solid dark slate background, orthographic locked views, fixed scale.")
NEG=("camera move, cut, zoom, labels, letters, panels moving, extra legs, extra crab, fused legs, "
     "missing claw, shadows, background objects, color changes, duplicate animals, monochrome, "
     "sketch, outlines, line art, motion blur, jpeg, watermark")

def run(cfg):
    start=time.perf_counter()
    base=cfg.base.resolve()
    root=base/"wan"
    weights=base.parent/"MoCap03/weights/split_files"
    dest=root/"runs"/cfg.tag
    dest.mkdir(parents=True,exist_ok=False)
    nodes,Sampling,_,_,torch,mm=setup(root,cfg.comfy.resolve())
    from comfy_extras.nodes_wan import Wan22FunControlToVideo as Fun
    import cv2
    import numpy as np
    import folder_paths
    cv2.setNumThreads(1)
    if torch.cuda.mem_get_info()[0]<10*2**30:
        raise RuntimeError("Not enough free GPU memory")
    guide=root/"guide"
    summary=json.loads((guide/"guide.json").read_text())
    contacts=json.loads((guide/"contact.json").read_text())
    assert all(not contacts[k]["pairs"] for k in ("out","in"))
    note=dict(text=TEXT,negative=NEG,seed=cfg.seed,steps=cfg.steps,shift=8,cfg=5.,stride=cfg.stride,
              modes=cfg.modes,torch=str(torch.__version__),events=[],files={},inputs={},weights={})
    def event(tag):
        torch.cuda.synchronize()
        rec=dict(tag=tag,sec=round(time.perf_counter()-start,3),peak_MiB=torch.cuda.max_memory_allocated()//2**20,
                 reserved_MiB=torch.cuda.max_memory_reserved()//2**20,free_MiB=torch.cuda.mem_get_info()[0]//2**20)
        note["events"].append(rec)
        (dest/"metrics.json").write_text(json.dumps(note,indent=2))
        print("WAN",tag,rec["sec"],rec["free_MiB"],flush=True)
    names={}
    generation=any(m!="codec" for m in cfg.modes)
    for entry,h in FUN.items():
        category,name=entry.split("/")
        if not generation and category!="vae":
            continue
        folder_paths.add_model_folder_path(category,str(weights/category),is_default=True)
        p=Path(folder_paths.get_full_path_or_raise(category,name)).resolve()
        assert p==(weights/entry).resolve() and sha(p)==h
        names[category]=name
        note["weights"][entry]=h
    event("verified")
    reference=cv2.imread(str(guide/"reference.png"))
    H,W=reference.shape[:2]
    assert H==288 and W==864
    ref=torch.from_numpy(reference[:,:,::-1].copy()).unsqueeze(0).float()/255.
    with torch.inference_mode():
        if generation:
            clip=nodes.CLIPLoader().load_clip(names["text_encoders"],"wan","default")[0]
            text=nodes.CLIPTextEncode()
            pos=text.encode(clip,TEXT)[0]
            neg=text.encode(clip,NEG)[0]
            event("text")
            del clip
            mm.unload_all_models()
            gc.collect()
            mm.soft_empty_cache()
            model=nodes.UNETLoader().load_unet(names["diffusion_models"],"default")[0]
            patched=Sampling().patch(model,8.)[0]
            event("model")
        vae=nodes.VAELoader().load_vae(names["vae"])[0]
        for mode in cfg.modes:
            for name in cfg.cases:
                path=guide/(name+".npz")
                tag=mode+"-"+name
                assert sha(path)==summary["cases"][name]["sha"]
                note["inputs"][name]=sha(path)
                with np.load(path) as a:
                    image=a["bgr"][::cfg.stride]
                    edge=a["edge"][::cfg.stride]
                n=len(image)
                assert np.array_equal(image[0],reference)
                x=torch.from_numpy(image[:,:,:,::-1].copy()).float()/255.
                if mode=="codec":
                    result=vae.decode(vae.encode(x))
                else:
                    control=torch.from_numpy(edge).float().unsqueeze(-1).repeat(1,1,1,3)/255.
                    if mode in ("colour","five_rgb"):
                        control=x.clone()
                    if mode in ("five","five_rgb","fixed"):
                        keep=[0,n//4,n//2,n*3//4,n-1]
                        gaps=[j for j in range(n) if j not in keep]
                        # Only five masks are read. Intersect their lines for the stationary context.
                        control[gaps]=control[keep].amin(0) if mode=="fixed" else .5
                    inputs=Fun.execute(pos,neg,vae,W,H,n,1,ref_image=ref,control_video=control)
                    positive,negative,latent=inputs.result
                    event(tag+"-condition")
                    sampled=nodes.common_ksampler(patched,cfg.seed,cfg.steps,5.,"uni_pc","simple",
                                                   positive,negative,latent)[0]
                    event(tag+"-sample")
                    result=nodes.VAEDecode().decode(vae,sampled)[0]
                result=result.reshape(n,H,W,3)
                assert torch.isfinite(result).all() and float(result.std())>.02
                bgr=np.ascontiguousarray((result.cpu().numpy()[:,:,:,::-1]*255).round().clip(0,255).astype(np.uint8))
                file=dest/(tag+".npz")
                np.savez_compressed(file,bgr=bgr)
                note["files"][tag]=sha(file)
                assert cv2.imwrite(str(dest/(tag+".png")),np.vstack([bgr[0],bgr[n//2],bgr[-1]]))
                event(tag+"-saved")
        event("finished")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("base",type=Path)
    p.add_argument("comfy",type=Path)
    p.add_argument("tag")
    p.add_argument("--seed",type=int,default=403271)
    p.add_argument("--steps",type=int,default=22)
    p.add_argument("--stride",type=int,choices=(1,2,4),default=1)
    p.add_argument("--modes",nargs="+",choices=("codec","edge","five","colour","five_rgb","fixed"),default=["edge","five"])
    p.add_argument("--cases",nargs="+",choices=("out","in"),default=["out","in"])
    run(p.parse_args())
