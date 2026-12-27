"""Compile the offline pilot. Keep the heavy evidence on the local machine."""
import argparse
import base64
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from motion import Archive, VERSION, check, np, read
from episodes import (samples, episodes, examples, totals, sampling, text_report, verify,
                      json_line, records, LABELS, CONTROLS)
from shell import VARIANTS, shell
from study import verify_study


def packed(a):
    return base64.b64encode(np.asarray(a, dtype="<f4").tobytes()).decode("ascii")


def payload(data, study, rows, old, events, picks):
    out = dict(labels=LABELS, events=events, picks=picks, controls=CONTROLS,
               names={n: v["title"] for n, v in data.cards.items()}, shapes={}, tracks={})
    for s in "LR":
        bones = [data.bones.index(name+s) for name in ("Radius", "Carpus", "PawF")]
        ids, faces, raw = data.patch(s)
        face_id = {tuple(f): i for i, f in enumerate(raw)}

        def model(weights, triangles):
            w = weights.reshape(len(weights), 32, 4)
            subset = w[:, bones]
            check(np.array_equal(w.sum(axis=1), subset.sum(axis=1)), "Unexpected fourth influence")
            return dict(w=packed(subset), faces=triangles.tolist())

        shapes = out["shapes"][s] = dict(full=model(data.weights[ids], faces))
        for key, args in VARIANTS.items():
            _, weights, triangles = shell(data, s, *args)
            shapes[key] = model(weights, triangles)

        for tag, source, matrices in (("Hound02", rows, data.mat), ("Original", old, data.original)):
            proxies = study["proxy"][tag]
            for (name, side), r in source.items():
                if s != side:
                    continue
                start, n = data.clips[name]
                marks = np.zeros(n, int)
                for i, key in enumerate(VARIANTS):
                    for clip, paw, a, b in proxies[key]["ranges"]:
                        if clip == name and paw == s:
                            check(0 <= a <= b < n and not (marks[a:b+1] & (1 << i)).any(), "Proxy range")
                            marks[a:b+1] |= 1 << i
                pairs = {round(f*4): [face_id[tuple(a)], face_id[tuple(b)]]
                         for f, _, a, b in data.cross[tag][name][s]}
                keys = np.asarray(data.book["clips"][name]["root"]).T
                root = np.stack([np.interp(np.arange(n)/240, keys[0], row) for row in keys[1:]], axis=1)
                mat = matrices[start:start+n].reshape(n, 32, 4, 3)[:, bones]
                values = np.column_stack((r["points"].reshape(n, 15), r["angle"], r["back"],
                                          r["score"], np.where(r["stance"], r["drift"], -1),
                                          r["flags"], r["count"], marks, root, mat.reshape(n, 36)))
                check(values.shape == (n, 63), "Page schema")
                out["tracks"][tag+"/"+name+"/"+s] = dict(n=n, values=packed(values), pairs=pairs)
    return out


def build(data, study, template):
    verify_study(study)
    current, old = samples(data), samples(data, True)
    events = episodes(current)
    picks = examples(events)
    short = text_report(current, events, picks)
    decoded = verify(short, data)
    check(decoded == 13450, "Incomplete summary")
    summary = dict(version=VERSION, hz=240, frames_per_second=60, coverage=decoded,
                   current=totals(current), original_jumps=totals(old), events=events,
                   picks=picks, controls=CONTROLS, sampling=sampling(events, current))
    for tag, rows in (("Hound02", current), ("Original", old)):
        actual = {(n, s, int(k)) for (n, s), r in rows.items() for k in np.flatnonzero(r["flags"] & 3)}
        for key in VARIANTS:
            v = study["proxy"][tag][key]
            predicted = {(n, s, k) for n, s, a, b in v["ranges"] for k in range(a, b+1)}
            check((v["hit"], v["missed"], v["extra"]) ==
                  (len(actual & predicted), len(actual-predicted), len(predicted-actual)), "Proxy mismatch")
    summary["support"] = dict(
        samples=sum(int(r["stance"].sum()) for r in current.values()),
        flagged=sum(int(np.count_nonzero(r["flags"][r["stance"]])) for r in current.values()),
        max_drift_mm=max((float(r["drift"].max()), n, s, int(r["drift"].argmax())/4)
                         for (n, s), r in current.items()))
    summary["thresholds"] = {}
    for limit in (55, 60, 65, 70):
        hits = {(n, s): int(np.count_nonzero(r["eligible"] & (r["score"] >= limit)))
                for (n, s), r in current.items()}
        summary["thresholds"][limit] = [sum(hits.values()), len({n for (n, s), v in hits.items() if v})]
    result = {"samples.jsonl": "".join(json_line(row) for row in records(current)),
              "positive.jsonl": "".join(json_line(row[:4]) for row in records(current) if row[3]),
              "short.txt": short}
    summary["utf8"] = {name: dict(bytes=len(t.encode()), characters=len(t), lines=t.count("\n"))
                       for name, t in result.items()}
    result["episodes.json"] = json_line(summary)
    check(template.count("/*PILOT*/") == 1, "Missing page slot")
    obj = payload(data, study, current, old, events, picks)
    obj["summary"] = summary["utf8"]
    obj["experiments"] = {tag: {k: [r["hit"], r["missed"], r["extra"]] for k, r in own.items()
                                 if k in VARIANTS} for tag, own in study["proxy"].items()}
    result["index.html"] = template.replace("/*PILOT*/", json_line(obj).replace("<", "\\u003c"))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path, help="directory containing study.json")
    parser.add_argument("--verify", action="store_true", help="read-only recheck of all five outputs")
    args = parser.parse_args()
    base = args.output.resolve()
    check(not base.is_relative_to(args.archive.resolve()), "Output must be outside the source archive")
    data = Archive(args.archive)
    products = build(data, read(base/"study.json"), (HERE/"viewer.html").read_text(encoding="utf-8"))
    if not args.verify:
        check(not any((base/f).exists() for f in products), "Use a fresh output directory")
        for f, text in products.items():
            with (base/f).open("xb") as dest:
                dest.write(text.encode())
    for f, text in products.items():
        check((base/f).read_bytes() == text.encode(), "Output changed: "+f)
    n = verify((base/"short.txt").read_text(encoding="utf-8"), data)
    print("PASS", VERSION, n, "decoded samples", read(base/"episodes.json")["utf8"])


if __name__ == "__main__":
    main()
