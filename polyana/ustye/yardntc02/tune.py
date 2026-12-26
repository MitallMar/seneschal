"""Create a second decoder with literal coefficient offsets for the same arithmetic and the same sampler."""
from pathlib import Path
import sys
bench=Path(sys.argv[1])/'bench'
source=(bench/'nt.gdshader').read_text('utf8')
start=source.index('    for(int g=')
end=source.index('    al=clamp',start)
rows=[]
for layer,(ni,ng,woff,boff) in enumerate([(48,16,0,0),(64,12,768,16),(48,8,1536,28),(32,3,1920,36)]):
    for g in range(ng):
        rows += ['    {',f'        vec4 v=net_b[{boff+g}];']
        for j in range(ni):
            if layer==0 and (j//4 in (3,7) or j>=46):continue
            rows.append(f"        v += net_w[{woff+ni*g+j}] * v{layer}[{j//4}].{'xyzw'[j%4]};")
        v=f'v*net_s[{boff+g}]'
        if layer<3:v='quantize_nt('+v+')'
        rows += [f'        v{layer+1}[{g}]={v};','    }']
flat=source[:start]+'\n'.join(rows)+'\n'+source[end:]
(bench/'static.gdshader').write_text(flat,'utf8')
s=(bench/'quarter.gd').read_text('utf8')
s=s.replace('"n8f":"NTC 8 ×4"','"n8f":"NTC 8 ×4","n8q":"NTC 8 · развёртка","n4q":"NTC 4 · развёртка","n8qf":"NTC 8 ×4 · развёртка"')
s=s.replace('var spatial_shader:Shader','var spatial_shader:Shader\nvar fixed_shader:Shader')
s=s.replace('        sh.shader=spatial_shader','''        if profile.contains("q"):
            if fixed_shader==null:fixed_shader=load("res://static.gdshader")
            sh.shader=fixed_shader
        else:sh.shader=spatial_shader''')
s=s.replace('"n8f":"raw"','"n8f":"n8q","n8q":"n4q","n4q":"n8qf","n8qf":"raw"')
s=s.replace('<=KEY_F6:', '<=KEY_F9:').replace('F1–F6','F1–F9')
s=s.replace('["raw","bc","hq","n4","n8","n8f"][e.keycode','["raw","bc","hq","n4","n8","n8f","n8q","n4q","n8qf"][e.keycode')
s=s.replace('["bc","hq","n4","n8","n8f","bc"]','["bc","hq","n4","n8","n8f","n8q","n4q","n8qf","bc"]')
(bench/'quarter.gd').write_text(s,'utf8')
