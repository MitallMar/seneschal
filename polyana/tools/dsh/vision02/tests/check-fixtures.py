"""Prove the new fixtures decode in the test environment (Pillow), and record it.

A magic-byte-only checker is not enough: it accepted the old broken JPEG.
This script decodes every fixture with Pillow and also verifies the manifest.
It exits non-zero on any decode/format mismatch.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
EXPECTED = {
    "vision-png.png": ("PNG", (224, 112), "RGB"),
    "vision-jpeg.jpg": ("JPEG", (224, 112), "RGB"),
}


def main() -> int:
    manifest = json.loads((HERE / "fixtures" / "fixtures.json").read_text(encoding="utf-8"))
    tests = []
    try:
        for name, (fmt, size, mode) in EXPECTED.items():
            path = HERE / "fixtures" / name
            data = path.read_bytes()
            with Image.open(path) as image:
                image.load()
                assert image.format == fmt, (name, image.format)
                assert image.size == size, (name, image.size)
                assert image.mode == mode, (name, image.mode)
                assert image.getbbox() is not None
            entry = manifest[name]
            assert entry["bytes"] == len(data)
            assert entry["sha256"] == hashlib.sha256(data).hexdigest()
            tests.append({
                "name": f"pillow_decodes_self_made_{fmt.lower()}",
                "status": "passed",
                "details": f"{name}: {fmt} {size[0]}x{size[1]} {mode}, {len(data)} bytes, full load() succeeded",
            })
        # Confirm the old fixture really is not a decodable JPEG, so the new
        # fixture is known to fix a real defect rather than a cosmetic one.
        old = HERE.parent.parent / "checkpoint" / "tests" / "fixtures" / "pixel.jpg"
        if old.exists():
            try:
                with Image.open(old) as legacy:
                    legacy.load()
                tests.append({"name": "legacy_broken_jpeg_is_detectable", "status": "failed", "details": "legacy JPEG unexpectedly decoded"})
                failed = True
            except Exception as error:  # noqa: BLE001 - diagnostic text is useful here
                tests.append({"name": "legacy_broken_jpeg_is_detectable", "status": "passed", "details": f"Pillow rejects old fixture: {type(error).__name__}: {str(error)[:100]}"})
                failed = False
        else:
            tests.append({"name": "legacy_broken_jpeg_is_detectable", "status": "skipped", "details": "legacy checkpoint fixture is not present in this copy"})
            failed = False
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / "fixture-results.json").write_text(json.dumps({"tests": tests}, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"tests": tests}, indent=2))
        return 1 if failed else 0
    except Exception as error:  # noqa: BLE001
        tests.append({"name": "pillow_fixture_decode", "status": "failed", "details": f"{type(error).__name__}: {str(error)[:300]}"})
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / "fixture-results.json").write_text(json.dumps({"tests": tests}, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"tests": tests}, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
