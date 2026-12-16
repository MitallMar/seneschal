from pathlib import Path
import json, hashlib
from launch import w, src, dst, snapshot

snapshot("verify")
ref = json.loads((w / "original.json").read_text())["sha256"]


def modified(root):
    def checksum(f):
        with f.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    return [k for k, v in ref.items() if checksum(root / k) != v]


assert modified(src) == []
changed = modified(dst)
print(len(ref), "original files, changed in copy:", changed)
assert changed == ["AnnaC1.uproject"]
