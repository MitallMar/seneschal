"""Запуск через blender --background --factory-startup --disable-autoexec файл.blend --python-exit-code 1 --python blend_paths.py"""
import bpy
import json
from pathlib import Path

if not bpy.data.filepath:
    raise RuntimeError("Укажите .blend до --python")
paths = sorted({str(Path(p)) for p in bpy.utils.blend_paths(absolute=True, packed=False)
                if p and p != "//"})
# Токены последовательностей, UDIM и каталоги требуют отдельной проверки.
manual = [p for p in paths if any(t in p for t in ("#", "%", "<", ">")) or Path(p).is_dir()]
missing = [p for p in paths if p not in manual and not Path(p).is_file()]
print("SENESCHAL_PATHS", json.dumps(dict(file=bpy.data.filepath, total=len(paths),
      paths=paths, missing=missing, manual=manual), ensure_ascii=False))
