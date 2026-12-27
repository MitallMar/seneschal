"""Re-use the verified wrist sampler for any rig with the same socket contract."""
import sys
from pathlib import Path
src=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src/'bracer02'))
from survey import survey
args=sys.argv[sys.argv.index('--')+1:]
survey(Path(args[0]),Path(args[1]),moving=True)
