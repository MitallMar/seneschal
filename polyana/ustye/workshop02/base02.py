"""Trusted locations. Standalone workshop code lives beside the project, registration is separate."""
import sys
import os
from pathlib import Path
HERE=Path(__file__).resolve().parent
USTYE=HERE.parent
ROOT=USTYE.parents[1]
SKILLS=ROOT/'polyana/codex-skills/packages'
E=SKILLS/'equipment-workshop/scripts/equipment'
SH=USTYE/'shield01'
OUTFIT=USTYE/'outfit01'
sys.path[:0]=[str(HERE),str(E.parent),str(SH),str(OUTFIT)]
from equipment.common import fresh,require,sha,read,save,BLENDER,FROZEN_SCULTA as SCULTA
from equipment.catalog import Catalog
from bridge import ROOM,ART,ENGINE,BASE,KIT,BODIES
WORK=Path(os.environ.get('EQUIPMENT02_WORK','C:/Polyana/_work/Ustye/Workshop02'))
HIDDEN=getattr(__import__('subprocess'),'CREATE_NO_WINDOW',0)
CODES=('orc_m','human_m','human_f','orc_f','saive_m','saive_f')
NAMES=('Орк · мужчина','Человек · мужчина','Человек · женщина','Орк · женщина','Сайвэ · мужчина','Сайвэ · женщина')
