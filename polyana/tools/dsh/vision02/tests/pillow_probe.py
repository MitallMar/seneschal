"""Pillow decode probe used by Node tests without a child-process pipe.

Usage: python -B pillow_probe.py <input-bytes> <output-json>.
The Node sandbox in this job does not allow piped child-process stdio, so the
probe exchanges data only through files inside the job result directory.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image


def main() -> int:
    result = {"ok": False, "error": "decode not attempted"}
    try:
        with Image.open(sys.argv[1]) as image:
            image.load()
            result = {
                "ok": True,
                "format": image.format,
                "mode": image.mode,
                "width": image.width,
                "height": image.height,
            }
    except Exception as error:  # noqa: BLE001 - the diagnostic is test data
        result = {"ok": False, "error": f"{type(error).__name__}: {str(error)[:300]}"}
    Path(sys.argv[2]).write_text(json.dumps(result), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
