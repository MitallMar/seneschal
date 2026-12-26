"""Use the original Yard40 cameras, shaders, lights and render settings on a separate project."""
from pathlib import Path
import sys
src=Path(__file__).parent
dest=Path(sys.argv[1])/'bench'
orig=src.parent/'yard40'
s=(orig/'quarter.gd').read_text('utf8')
s=s.replace('"bc":"Стандарт","hq":"Высокое качество"','"bc":"Стандарт BC1 / BC5","hq":"Высокое BC7","n4":"NTC 4 · распаковано","n8":"NTC 8 · распаковано"')
s=s.replace('var image:=load(path) as Texture2D','var image:=get_map(profile,name)')
s=s.replace('package[path]=load("res://"+code+"/"+path)','package[path]=get_map(code,path)')
s=s.replace('    if mode=="paired":call_deferred("paired")','    if mode=="check":call_deferred("check_switch")')
s=s.replace('    else:call_deferred("bench")','    else:fail("Only capture and view are supported")')
s=s[:s.index('func viewport_count(')]+s[s.index('func grab('):]
s=s[:s.index('func paired(')]+s[s.index('func controls('):]
s=s.replace('    if mode=="view":\n        controls()', '    if mode=="view":\n        choose(4)\n        controls()')
s=s.replace('if e.keycode in [KEY_TAB,KEY_B]:switch_to({"raw":"bc","bc":"hq","hq":"raw"}[profile])','if e.keycode in [KEY_TAB,KEY_B]:switch_to({"raw":"bc","bc":"hq","hq":"n4","n4":"n8","n8":"raw"}[profile])\n        if e.keycode>=KEY_F1 and e.keycode<=KEY_F5:switch_to(["raw","bc","hq","n4","n8"][e.keycode-KEY_F1])')
s=s.replace('Tab   материал','F1–F5   материал')
s+='\n'+(src/'texture.gd').read_text('utf8')
(dest/'quarter.gd').write_text(s,'utf8')
(dest/'project.godot').write_text((orig/'project.godot').read_text('utf8').replace('Устье · 40 зданий','Устье · NTC на 40 зданиях'),'utf8')
