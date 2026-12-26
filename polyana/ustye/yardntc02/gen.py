"""Assemble the shaders and the project copy without any predecoded NTC assets."""
import json,shutil,hashlib,sys
from pathlib import Path
src=Path(__file__).parent
yard,prior,out=map(Path,sys.argv[1:4])
bench=out/'bench'
for d in ['bench','preview','runs','views','tables','logs','check','review']:(out/d).mkdir(exist_ok=True,parents=True)
for d in ['geo','raw','bc','hq','.godot/imported']:
    if not (bench/d).exists():shutil.copytree(yard/'bench'/d,bench/d)
for f in ['project.godot','quarter.tscn','hashes.json','bindings.json','export_presets.cfg','.godot/uid_cache.bin','.godot/.gdignore']:
    shutil.copyfile(yard/'bench'/f,bench/f)
for f in ['network.gd','probe.gd']:shutil.copyfile(src/f,bench/f)
for k in ['n4','n8']:
    target=bench/'sets'/k;target.mkdir(exist_ok=True,parents=True)
    for f in (prior/'runs'/k).glob('*.ntc'):
        if not (target/f.name).exists():shutil.copyfile(f,target/f.name)
        assert hashlib.sha256((target/f.name).read_bytes()).hexdigest()==json.loads(f.with_suffix('.json').read_text())['sha256']
    assert len(list(target.glob('*.ntc')))==14
cfg=bench/'export_presets.cfg'
cfg.write_text(cfg.read_text().replace('include_filter="*.json"','include_filter="*.json,*.ntc"'))
pr=bench/'project.godot'
pr.write_text(pr.read_text().replace('Устье · 40 зданий','Устье · NVIDIA NTC в шейдере'))
body=(src/'decode.gdshaderinc').read_text('utf8')
code=[]
for layer,(ni,ng,woff,boff) in enumerate([(48,16,0,0),(64,12,768,16),(48,8,1536,28),(32,3,1920,36)]):
    code.extend([f'    for(int g=0;g<{ng};g++) {{',f'        vec4 v=net_b[{boff}+g];',f'        int addr={woff}+{ni}*g;'])
    for j in range(ni):
        if layer==0 and (j//4 in (3,7) or j>=46):continue
        code.append(f"        v += net_w[addr+{j}] * v{layer}[{j//4}].{'xyzw'[j%4]};")
    last=f'v*net_s[{boff}+g]'
    if layer<3:last='quantize_nt('+last+')'
    code.extend([f'        v{layer+1}[g]={last};','    }'])
body=body.replace('    // LAYERS','\n'.join(code))
verify='shader_type canvas_item;\nrender_mode unshaded;\n'+body+'''
uniform int layer_index;
void fragment() {
    vec2 p=floor(UV*vec2(576.,192.));
    float col=floor(p.x/192.);
    vec2 cell=mod(p,192.);
    vec4 meta=lod_info[layer_index];
    vec2 texel=floor((cell+.5)*meta.x/192.);
    vec3 a,b,c;
    infer_nt(texel,meta,a,b,c);
    COLOR=vec4((col<1.)?a:((col<2.)?b:c),1.);
}
'''
(bench/'verify.gdshader').write_text(verify,'utf8')
if (src/'surface.gdshaderinc').exists():
    stage=(src/'surface.gdshaderinc').read_text('utf8').replace('// NETWORK',body)
    (bench/'nt.gdshader').write_text(stage,'utf8')
base=(src.parent/'yard40/quarter.gd').read_text('utf8')
base=base.replace('const TITLES={"raw":"Без сжатия","bc":"Стандарт","hq":"Высокое качество"}','const TITLES={"raw":"Оригинал","bc":"BC1 / BC5","hq":"BC7","n4":"NTC 4 ×1","n8":"NTC 8 ×1","n8f":"NTC 8 ×4"}')
base=base.replace('    if rd!=null:', '    if profile.begins_with("n"):\n        asset_status()\n    elif rd!=null:')
base=base.replace('if tex.size()!=41 or mtl.size()!=25:', 'if (not profile.begins_with("n") and tex.size()!=41) or mtl.size()!=25:')
base=base.replace('    if mode=="view":\n        controls()', '    if mode in ["view","verify"]:\n        setup_viewer()\n        if mode=="verify":call_deferred("compare_test");return\n        choose(1)\n        controls()')
base=base.replace('    if mode=="paired":call_deferred("paired")\n    elif mode=="capture":', '    if mode=="capture":')
start=base.index('    var hashes:Dictionary=')
base=base[:start]+'    tex=make_package(profile)\n'+base[base.index('    var faces:Dictionary=',start):]
base=base.replace('mesh.set_surface_override_material(i,material(id,','mesh.set_surface_override_material(i,bind(id,')
assert 'mesh.set_surface_override_material(i,bind(id,' in base
base=base[:base.index('func grab(')]+(src/'binding.gd').read_text('utf8')+'\n'+base[base.index('func controls()'):]
base=base.replace('if e.keycode in [KEY_TAB,KEY_B]:switch_to({"raw":"bc","bc":"hq","hq":"raw"}[profile])','if e.keycode in [KEY_TAB,KEY_B]:switch_to({"raw":"bc","bc":"hq","hq":"n4","n4":"n8","n8":"n8f","n8f":"raw"}[profile])\n        if e.keycode>=KEY_F1 and e.keycode<=KEY_F6:switch_to(["raw","bc","hq","n4","n8","n8f"][e.keycode-KEY_F1])')
base=base.replace('Tab   материал','Tab / F1–F6   режим').replace('СТАРЫЙ ДВОР    /    40 ЗДАНИЙ','40 ЗДАНИЙ    /    VULKAN')
base=base.replace('clampi(requested,45,760)','clampi(requested,24,180)')
(bench/'quarter.gd').write_text(base,'utf8')
