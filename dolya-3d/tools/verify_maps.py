"""Replay all five Godot fixtures without writing into the project."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import chambers
import confluence
import meanders
import passages
import tunnels


def verify(module, *args):
    name = module.__name__ + ".json"
    expected = Path(__file__).resolve().parents[1] / name
    # The generators emit one JSON document. Intercept that final write only.
    with patch.object(Path, "write_text", autospec=True) as sink, redirect_stdout(StringIO()):
        module.bake(*args)
    sink.assert_called_once()
    path, data = sink.call_args.args
    if path != expected or data != expected.read_text(encoding="utf-8"):
        raise ValueError(f"{name} differs from its stored fixture")
    print(f"{name}  seed {module.SEED}  OK")


if __name__ == "__main__":
    verify(tunnels, tunnels.SEED)
    verify(chambers)
    verify(passages)
    verify(meanders)
    verify(confluence)
