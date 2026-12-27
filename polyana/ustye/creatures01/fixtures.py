"""Create independent input cards for a measurement probe and a different joint count."""
import copy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from forge.io_core import SRC, read, write
from forge.card import resolve

if __name__=="__main__":
    root=Path(sys.argv[1])
    root.mkdir(parents=True)
    family=read(SRC/"cards/m3.json")
    inherited=copy.deepcopy(family)
    inherited["common"]["limbs"]["1"]["sole"][0]=.981
    write(root/"wide.json",inherited)
    # This is a technical fixture, not a third creature.
    alt=copy.deepcopy(family["variants"]["taran"])
    alt["title"]="Проверка хвоста"
    pivot=[0,1.144,1.253]
    alt["joints"]={"tail":["hips",[0,1.012,1.203],pivot,"swing",45],
                   "tail_tip":["tail",pivot,[0,1.26,1.296],"swing",16]}
    family["variants"]["tailtest"]=alt
    resolve(family,"tailtest")
    write(root/"tail.json",family)
