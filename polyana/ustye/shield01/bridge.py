"""Common imports for the project checkout and the self-contained source kit."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE / 'scripts'
if not (SCRIPTS / 'equipment').is_dir():
    SCRIPTS = HERE.parents[1] / 'codex-skills/packages/equipment-workshop/scripts'
sys.path.insert(0, str(SCRIPTS))
from equipment.common import read, save, sha, require, FROZEN_SCULTA as SCULTA, BLENDER, fresh
from equipment.catalog import Catalog
FAMILY = read(HERE / 'family.json')
BASE = 'DI-0084@E11_model01'
KIT = 'DI-0045@pass01'
BODIES = ('human_m','human_f','orc_m','orc_f','saive_m','saive_f')
ART = Path('C:/Polyana/Dolya/art')
ROOM = ART / 'Outfit01/v01/room'
ENGINE = ART.parent / 'qa/Workshop01/runtime/Godot_v4.8-stable_win64_console.exe'
