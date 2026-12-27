"""Shield stock. All input lengths are mm. Origin at centre, rear surface Y=0, outside -Y."""
from pathlib import Path
import sys,os,subprocess,json
HERE=Path(__file__).resolve().parent
W02=HERE.parent/'workshop02'
sys.path.insert(0,str(W02))
from base02 import ART,SCULTA,BLENDER,SH,E,HIDDEN,ROOT,read,save,sha,require,fresh
from ledger import digest,inventory,Store
from equipment.glb import Glb,YUP
from equipment.common import numeric,keys
BASE=ART/'Workshop03/v01'
WORK=Path(os.environ.get('W04_WORK','C:/Polyana/_work/Ustye/Workshop04'))
from equipment.primitives import shift,coords,spin,loft,prism
sys.path.insert(0,str(HERE))
