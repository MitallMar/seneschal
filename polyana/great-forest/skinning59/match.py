import re, json, math, collections
from pathlib import Path

w = Path(__file__).parent
read = lambda n: json.loads((w / (n + ".json")).read_text())
L = set(read("labels"))


def tf(s):
    return list(map(float, re.findall(r"[XYZW]=(-?[0-9.]+)", s)))


trees = read("trees")
pairs = read("pairs")
pool = [(a, m, tf(s)) for a, m, t, s in pairs]
probs = []
maxes = [0, 0, 0]
matches = []
for a, m, *etc in trees:
    t = tf(etc[6])

    def cost(x):
        q = x[2]
        return (
            math.dist(q[4:7], t[4:7]),
            min(math.dist(q[:4], t[:4]), math.dist(q[:4], [-n for n in t[:4]])),
            math.dist(q[7:], t[7:]),
        )

    x = min((x for x in pool if x[1] == m), key=cost, default=None)
    if x and all(i < j for i, j in zip(cost(x), [0.01, 0.0001, 0.0001])):
        maxes = list(map(max, maxes, cost(x)))
        matches.append((a in L, x[0]))
        pool.remove(x)
    else:
        probs.append((a, a in L, m, cost(x) if x else None))
print(
    collections.Counter(matches), maxes, "unmatched", len(probs), probs[:10], len(pool)
)
print("bones", sum(r[6] for r in trees if r[0] in L))
print(
    "largest",
    collections.Counter(
        {m: sum(r[6] for r in trees if r[1] == m and r[0] in L) for _, m, *x in trees}
    ).most_common(5),
)
assert len(L) == 779 and len(pairs) == 783
assert sum(flag for flag, group in matches) == 779
assert not pool and not any(item[1] for item in probs)
assert all(tf(t) == [0, 0, 0, 1, 0, 0, 0, 1, 1, 1] for _, _, t, _ in pairs)
