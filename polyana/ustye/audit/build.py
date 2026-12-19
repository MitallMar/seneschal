"""Связь файлов Action01 с ярусом, исходниками и контрольным выпуском."""

import hashlib
import struct
from collections import Counter, deque

from pairs import loads, require

# Identifiers of the reference release. Renew only after reviewing a new build.
EXE = "6c64af312a62dd5f00b0215b23a376efdeda36c065e4409af89af43a3050a544"
SOURCE = "542dc5f5425e6bb5b57344667722a9f27d93d3ec6959aa7a80d40a8a4f935881"
LEVEL = "694408a87cd4ed829cb52be743ad1aa971b09bdafe83b395eab3d26da3b44962"


def release(path):
    with path.open("rb") as stream:
        result = hashlib.file_digest(stream, "sha256").hexdigest()
    require(result == EXE, "SHA-256 отличается от выпуска Action01")
    return {"sha256": result}


def sources(game, project):
    def files(folder):
        extensions = {".gd", ".gdshader", ".gdshaderinc", ".tscn", ".godot", ".cfg"}
        return {p.relative_to(folder) for p in folder.rglob("*")
                if p.suffix in extensions and p.is_file()
                and ".godot" not in p.relative_to(folder).parts
                and p.relative_to(folder).parts[:2] != ("actors", "source")}

    require(not game.samefile(project), "исходники и сборочная копия должны различаться")
    require((project / ".action01").is_file(), "нет отметки сборочной копии")
    left, right = files(game), files(project)
    require(left == right, f"состав сборки · {sorted(map(str, left ^ right))[:3]}")
    require(len(left) == 42, "отличается состав исходников Action01")
    for p in sorted(left):
        require((game / p).read_bytes() == (project / p).read_bytes(), f"отличается {p}")
    return {"same_files": len(left)}


def level(path):
    blob = path.read_bytes()
    require(blob[:4] == b"ACT1", "не карта Action01")
    offset = 8 + struct.unpack_from("<I", blob, 4)[0]
    require(8 < offset <= 1000008, "заголовок яруса")
    meta = loads(blob[8:offset])
    w, h, step = meta["w"], meta["h"], meta["step"]
    require((meta["schema"], meta["seed"], meta["depth"], meta["epoch"], w, h, step) ==
            ("action.layer.1", 3262, 1, 0, 960, 640, 2.5), "версия или ярус")
    n = w * h
    require(meta["source_sha256"] == SOURCE and len(blob) == offset + 3 * n, "источник или размер карты")
    tiles, links = blob[offset:offset + n], blob[-n:]
    require({i for i, t in enumerate(tiles) if t == 5} == {27 * w + 382, 27 * w + 383}, "настил")

    def index(point):
        x, y = point
        require(0 <= x < w * step and 0 <= y < h * step, "координаты за картой")
        return int(y / step) * w + int(x / step)

    # Godot enables a whole cell for any nonzero mask. Verify that every cardinal
    # adjacency is legal in both directions before relying on this simplification.
    start = index(meta["places"]["mouth"])
    seen = bytearray(n)
    seen[start] = 1
    todo = deque([start])
    while todo:
        i = todo.popleft()
        if not (w <= i < n - w and 0 < i % w < w - 1 and tiles[i] in (1, 5)):
            raise ValueError(f"выход за границу или проход вне пола · {i}")
        for bit, j in enumerate((i + 1, i + w, i - 1, i - w)):
            if bool(links[i] & (1 << bit)) != bool(links[j]):
                raise ValueError(f"переход {i} → {j} не совпадает с сеткой")
            if links[j] and not seen[j]:
                seen[j] = 1
                todo.append(j)
    require(sum(seen) == n - links.count(0) == meta["ground_count"] == 214513, "связность поля")
    finds, packs = meta["finds"], meta["patrols"]
    require(Counter(f["kind"] for f in finds) == {"mica": 4, "chip": 3, "iron": 10, "rare": 5}
            and len({f["id"] for f in finds}) == 22, "раскладка находок")
    require(all(index(f["approach"]) == f["cell"] and seen[f["cell"]] for f in finds), "подход к породе")
    require(len({p["id"] for p in packs}) == len(packs) == 14
            and sum(len(p["spawn"]) for p in packs) == 62, "состав стай")
    require(all(seen[index(pt)] for p in packs for pt in [p["home"], p["to"], *p["spawn"]])
            and all(seen[index(pt)] for pt in meta["places"].values()), "недоступная точка")
    require(hashlib.sha256(blob).hexdigest() == LEVEL, "изменился level.bin")
    return {"reachable": sum(seen), "finds": len(finds), "packs": len(packs)}
