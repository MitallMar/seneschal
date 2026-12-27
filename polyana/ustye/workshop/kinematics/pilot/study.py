"""One-off local measurement for the pilot, not needed when browsing the result."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion import Archive, FILES, check
from geometry import recount
from shell import probe


def verify_study(study):
    check(study["inputs"] == FILES, "Archive mismatch")
    for tag, n, pos in (("Hound02", 13450, 418), ("Original", 2300, 586)):
        ref = study["surface"][tag]
        check(ref["samples"] == n and ref["positive"] == pos, "Incomplete detector pass")
        for key in ("missing", "extra", "unconfirmed_pairs", "different_counts", "mixed"):
            check(ref[key] == 0, tag + " " + key)
        model = study["proxy"][tag]
        check(model["samples"] == n, "Proxy coverage")
        for key in ("ellipse8", "offset8", "sparse8", "joint8", "capsules100", "capsules110"):
            v = model[key]
            check(v["hit"] + v["missed"] == pos and v["extra"] <= n-pos, "Proxy count")
            if "ranges" in v:
                check(sum(b-a+1 for _, _, a, b in v["ranges"]) == v["hit"] + v["extra"], "Proxy spans")


if __name__ == "__main__":
    output = Path(sys.argv[2])
    check(not output.exists(), "Use a fresh filename")
    data = Archive(Path(sys.argv[1]))
    report = dict(inputs=FILES, surface=recount(data), proxy=probe(data))
    verify_study(report)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, allow_nan=False, separators=(",", ":"))
    print("PASS independent geometry and proxies", output.name, output.stat().st_size)
