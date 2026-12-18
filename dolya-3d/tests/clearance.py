"""Read the built-in layer and compare a lakeside path with an open hall."""
from collections import deque
from pathlib import Path
import json

data = json.loads((Path(__file__).resolve().parents[1] / "layer.json").read_text(encoding="utf-8-sig"))
assert data["map_id"] == "4dbb4b8c95a71d69" and data["step_m"] == 2.5
width = data["width"]
tiles = bytearray()
runs = data["tiles"]
for count, value in zip(runs[::2], runs[1::2]):
    tiles.extend(bytes([value]) * count)
assert len(tiles) == width * data["height"]
route = next(r for r in data["routes"] if r["target"] == "third")
neighbours = (1, -1, width, -width)


def flood(area, start):
    if start not in area:
        return set()
    seen = {start}
    queue = deque([start])
    while queue:
        p = queue.popleft()
        for delta in neighbours:
            other = p + delta
            if other in area and other not in seen:
                seen.add(other)
                queue.append(other)
    return seen


def measure(branch, left, top):
    # Both squares are strictly inside the full layer, including the halo.
    square = {(224 + top + y) * width + 808 + left + x
              for x in range(40) for y in range(40)}
    floor = {p for p in square if tiles[p] == 1}
    path = route[branch]["cells"]
    local = [p for p in path if p in square]
    assert set(local) <= floor
    assert path.index(local[-1]) - path.index(local[0]) + 1 == len(local)
    assert flood(floor, local[0]) == floor
    # Block only floor touching rock by a side. Read outside the cut too.
    margin = {p for p in floor if any(tiles[p + d] == 0 for d in neighbours)}
    kept = floor - margin
    reachable = flood(kept, local[0])
    result = (len(floor), len(local), len(margin), len(margin.intersection(local)),
              len(reachable), local[-1] in reachable)
    print(branch, result)
    return result


if __name__ == "__main__":
    print("floor, route, removed, route cells lost, reachable, exit reached")
    assert measure("a", 85, 40) == (243, 40, 65, 9, 178, True)
    assert measure("b", 6, 108) == (1393, 33, 32, 0, 1361, True)
