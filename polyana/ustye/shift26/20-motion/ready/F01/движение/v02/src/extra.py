"""Additional animation thumbnails, rendered originals stay in the same folder."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from sheets import sheets,folder
for clip in sys.argv[2:]:
    items=sorted(p.stem for p in folder.glob(clip+'_*.png'))
    assert len(items)==14,(clip,len(items))
    sheets(clip,items,7,244,276)
