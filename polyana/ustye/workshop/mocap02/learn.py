"""One upstream Reader. Two banks of heat maps share all feature extraction.
The first can abstain. The second is a weak amodal estimate, never a visibility label.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import DINO, SEEDS, arrayfile, digest, json, norm, np, quant, read, write
import math
import argparse
import time
from concurrent.futures import ThreadPoolExecutor
import cv2
import torch

cv2.setNumThreads(1)
torch.set_num_threads(2)


class Corpus:
    def __init__(self, base, part):
        folder = base / "corpus" / part
        allowed = "guard-smoke" if part == "smoke" else "guard"
        rec = read(base / "logs" / (allowed + ".json"))["splits"][part]
        assert digest(folder / "selected.json") == rec["hash"]
        assert digest(folder / "info.json") == rec["hash_info"]
        self.arr = arrayfile(folder / "labels.npz")
        self.png = (folder / "rgb.pack").read_bytes()
        from hashlib import sha256

        h = read(folder / "info.json")["sha"]
        assert (
            sha256(self.png).hexdigest() == h["rgb.pack"]
            and digest(folder / "labels.npz") == h["labels.npz"]
        )
        self.indices = (np.asarray(read(folder / "selected.json"))[:, None] * 3 + np.arange(3)).ravel()
        self.pool = ThreadPoolExecutor(4)

    def image(self, i):
        start, end = self.arr["offset"][i : i + 2]
        x = cv2.imdecode(np.frombuffer(self.png, np.uint8, end - start, start), cv2.IMREAD_COLOR)
        assert x.shape == (self.arr["size"][i],) * 2 + (3,)
        return x if len(x) == 448 else cv2.resize(x, (448, 448), interpolation=cv2.INTER_LINEAR)

    def batch(self, indices):
        rgb = np.stack(list(self.pool.map(self.image, indices)))
        u = self.arr["uv"][indices] * (448 / self.arr["size"][indices, None, None])
        v = self.arr["visible"][indices]
        return (
            torch.as_tensor(rgb, device="cuda"),
            torch.as_tensor(u, dtype=torch.float32, device="cuda"),
            torch.as_tensor(v, device="cuda"),
        )


def boot(base):
    import stock

    stock.modules(base)
    import video2rig.reader.net as net

    assert digest(base / "dinov2-small/model.safetensors") == DINO
    torch.manual_seed(SEEDS["optim"])
    torch.backends.cudnn.benchmark = False
    model = net.Reader(112, backbone=str(base / "dinov2-small")).to(
        device="cuda", memory_format=torch.channels_last
    )
    model.vit.set_use_kernels(False)
    assert not model.vit.use_kernels
    model.train()
    return net, model


def infer(net, model, rgb):
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        heat = model(net.normalise(rgb))
        uv, conf = net.decode(heat.float())
    return uv.cpu().numpy(), conf.cpu().numpy()


def assessment(u, c, target, visible, cut=0.35):
    seen = c[:, :56] >= cut
    e = norm(u[:, :56] - target)
    a = norm(u[:, 56:] - target)
    ok = seen & visible
    false = (seen & ~visible).sum() / max(1, (~visible).sum())
    return dict(
        n=int(visible.sum()),
        seen=float(ok.sum() / visible.sum()),
        hidden_false=float(false),
        px=quant(e[ok]),
        hit8=float(((e < 8) & ok).sum() / visible.sum()),
        amodal_visible=quant(a[visible]),
        amodal_hidden=quant(a[~visible]),
    )


def validate(net, model, data, bs=16):
    model.eval()
    vals = []
    for j in range(0, len(data.indices), bs):
        ids = data.indices[j : j + bs]
        rgb, u, v = data.batch(ids)
        vals.append((*infer(net, model, rgb), u.cpu().numpy(), v.cpu().numpy()))
    model.train()
    return assessment(*(np.concatenate(x) for x in zip(*vals)))


def augment(net, rgb, uv, step, steps):
    import torch.nn.functional as F

    x = net.normalise(rgb)

    # Jitter in the film plane only. Coordinates have origin at the outer pixel corner.
    def rand(*shape):
        return torch.rand((len(x),) + shape, device="cuda") * 2 - 1

    scale = 1 + rand(1, 1) * 0.056
    move = rand(1, 2) * 10
    u = (uv - 224) * scale + 224 + move
    A = torch.zeros(len(x), 2, 3, device="cuda")
    A[:, :, :2] = torch.eye(2, device="cuda") / scale
    A[:, :, 2] = -move[:, 0] / (224 * scale[:, 0])
    grid = F.affine_grid(A, x.size(), align_corners=False)
    y = F.grid_sample(x, grid, padding_mode="border", align_corners=False)
    match = rand(1, 1, 1) < (-0.3 if step < steps * 0.85 else 0.3)
    x = torch.where(match, x, y)
    uv = torch.where(match[:, 0], uv, u)
    x = x * (1 + 0.06 * rand(1, 1, 1)) + 0.07 * rand(3, 1, 1)
    return x.contiguous(memory_format=torch.channels_last), uv


def train(base, steps, bs, smoke):
    start = time.perf_counter()
    folder = base / ("probe_offline" if smoke else "network")
    folder.mkdir(exist_ok=False)
    assert torch.cuda.is_available()
    free, total = torch.cuda.mem_get_info()
    if free < 7.5 * 2**30:
        raise RuntimeError("Insufficient free VRAM")
    net, model = boot(base)
    data = Corpus(base, "smoke" if smoke else "train")
    val = data if smoke else Corpus(base, "valid")
    rng = np.random.default_rng(SEEDS["optim"])
    vit = [p for n, p in model.named_parameters() if n.startswith("vit.") and p.requires_grad]
    head = [p for n, p in model.named_parameters() if not n.startswith("vit.") and p.requires_grad]
    opt = torch.optim.AdamW([{"params": vit}, {"params": head}], weight_decay=0.01, fused=True)
    stats = dict(
        device=torch.cuda.get_device_name(),
        torch=str(torch.__version__),
        steps=steps,
        batch=bs,
        initial_free=free,
        total=total,
        smoke=smoke,
        optim=SEEDS["optim"],
        records=[],
    )
    best = -1
    step = 0
    history = []
    inds = np.empty(0, int)
    train0 = time.perf_counter()
    print("START", len(data.indices), len(val.indices), "setup", round(train0 - start, 3), flush=True)
    while step < steps:
        if len(inds) < bs:
            inds = np.r_[inds, rng.permutation(data.indices)]
        rgb, u, v = data.batch(inds[:bs])
        inds = inds[bs:]
        x, u = augment(net, rgb, u, step, steps)
        inside = ((u >= 0) & (u < 448)).all(-1)
        valid = torch.cat([v & inside, inside], 1)
        label = net.gaussians(
            u.repeat(1, 2, 1), valid.float(), sigma=1.6 if smoke else 2.0 - 0.7 * step / steps
        )
        with torch.autocast("cuda", dtype=torch.bfloat16):
            heat = model(x)
        weight = 1 + 9 * (label > 0.05).float()
        err = (weight * (heat.float() - label).square()).mean((2, 3))
        loss = (err[:, :56] + 0.72 * err[:, 56:]).sum(1).mean() * 100
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0, error_if_nonfinite=True)
        rate = (
            6e-4
            * min((step + 1) / (8 if smoke else 180), 1)
            * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * step / steps)))
        )
        opt.param_groups[0]["lr"] = rate * 0.1
        opt.param_groups[1]["lr"] = rate
        opt.step()
        step += 1
        history.append(loss.detach())
        if step == 1 or step % 100 == 0 or step == steps or smoke and step % 10 == 0:
            s = {
                "step": step,
                "loss": float(torch.stack(history).mean()),
                "sec": time.perf_counter() - train0,
                "alloc_MiB": torch.cuda.max_memory_allocated() // 2**20,
                "reserved_MiB": torch.cuda.max_memory_reserved() // 2**20,
                "free_MiB": torch.cuda.mem_get_info()[0] // 2**20,
            }
            history.clear()
            if step == steps or (not smoke and (step == 300 or step % 1000 == 0)):
                score = validate(net, model, val, bs)
                s["validation"] = score
                rank = score["hit8"] - 0.15 * score["hidden_false"] - 0.01 * score["amodal_visible"][0]
                if rank > best:
                    best = rank
                    stats["best"] = step
                    if not smoke:
                        torch.save(
                            dict(
                                model=model.state_dict(),
                                kps=digest(base / "fixture/keypoints.json"),
                                step=step,
                            ),
                            folder / "reader.pt",
                        )
            stats["records"].append(s)
            write(folder / "history.json", stats)
            print(json.dumps(s), flush=True)
    stats["duration"] = time.perf_counter() - start
    if not smoke:
        stats["sha"] = digest(folder / "reader.pt")
    write(folder / "history.json", stats)
    print("TRAIN_OK", round(stats["duration"], 2), stats["best"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("base", type=Path)
    p.add_argument("--steps", type=int, default=12000)
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--smoke", action="store_true")
    a = p.parse_args()
    train(a.base, a.steps, a.batch, a.smoke)
