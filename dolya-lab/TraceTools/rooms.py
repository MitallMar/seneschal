"""Export just the designed room footprints, never the corridor definitions."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "dolya-3d" / "tools"))
from meanders import survey, SEED, HALLS

if __name__ == "__main__":
    rooms, _ = survey(SEED)
    assert rooms.shape == (200, 200) and tuple(HALLS) == tuple("ABCDEFGH")
    Path(sys.argv[1]).write_bytes(rooms.astype("uint8").tobytes())
