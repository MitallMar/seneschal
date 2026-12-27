"""Workshop03. Read the issued models directly. No catalog rebuilds or editor imports."""
from pathlib import Path
import os,sys
D=Path(__file__).resolve().parent
PREV=D.parent/'workshop02'
sys.path.insert(0,str(PREV))
from base02 import ART,BLENDER,ENGINE,ROOT,OUTFIT,E,HIDDEN,SH,read,save,sha,require
from reading import Actor
from equipment.glb import Glb,YUP
from ledger import Store,digest,inventory
WORK=Path(os.environ.get('W03_WORK','C:/Polyana/_work/Ustye/Workshop03'))
SOURCE=Path(os.environ.get('W03_SOURCE',WORK/'source'))
ACT=SOURCE/'Outfit01/v01/room'
OLD=SOURCE/'Workshop02/v01'
sys.path.insert(0,str(D))  # Earlier workshops also have forge.py and film.py.
CARD=read(Path(os.environ.get('W03_CARD',D/'card.json')))
def item(code,lod):
    return OLD/CARD['source'].split('/')[-1]/CARD['fittings'][code]['size']/('steel_lod.glb' if lod else 'steel.glb')
def actor(code,lod):
    return ACT/code/('lod.glb' if lod else 'detail.glb')
