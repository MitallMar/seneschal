"""Reproduce the delivered code in a new private scratch directory without any provider."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from runner import HOME,check,require

if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    require(not root.is_relative_to(HOME),"choose a new QA directory outside the sources")
    root.mkdir(parents=True)
    require(sys.argv[2:] in ([],["--visual"],["--studio"]),"optional --visual or --studio")
    folder="studio_final" if "--studio" in sys.argv else "visual" if "--visual" in sys.argv else "received"
    ok,info=check(root,HOME/folder)
    print("PASS" if ok else "REJECTED",info)
    raise SystemExit(0 if ok else 1)
