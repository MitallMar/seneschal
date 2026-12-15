"""Внешний Python. Парный тест цоколя v15 с прежней и новой проверкой."""
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time


def previous_qa(path):
    import bpy
    from gate_uv import mesh_report
    o = bpy.data.objects['M15.Plinth'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    report = mesh_report(o)
    assert report['triangles']<=140000
    assert not any(report[k] for k in ('boundary','multi','winding','tiny','invalid_material'))
    rows = []
    for key in report['materials']:
        material = o.material_slots[int(key)].material
        nodes = material.node_tree.nodes
        output, = [n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
        assert output.inputs['Surface'].is_linked
        bs = output.inputs['Surface'].links[0].from_node
        assert bs.type=='BSDF_PRINCIPLED'
        visited = set()
        todo = [bs]
        images = []
        while todo:
            node = todo.pop()
            if node in visited:
                continue
            visited.add(node)
            if node.type=='TEX_IMAGE':
                im = node.image
                assert im and (node.inputs['Vector'].is_linked or o.data.uv_layers)
                images.append([im.name,im.colorspace_settings.name,bool(im.packed_file)])
            if node.type=='GROUP':
                assert node.node_tree
            todo.extend(l.from_node for s in node.inputs for l in s.links)
        rows.append(dict(material=material.name,images=sorted(images),
                         roughness=round(bs.inputs['Roughness'].default_value,4),
                         metallic=round(bs.inputs['Metallic'].default_value,4),
                         normal=bs.inputs['Normal'].is_linked))
    report['surfaces'] = rows
    with path.open('x',encoding='utf8') as stream:
        json.dump(report,stream,ensure_ascii=False,indent=2)


def compare(folder):
    old,geo,mat = [json.loads((folder/(s+'.json')).read_text('utf8')) for s in ('old','geometry','material')]
    row, = geo['objects']
    assert old['triangles']==row['triangles']==131930 and old['vertices']==row['vertices']
    assert not (geo['issues'] or mat['issues'] or row['zero_area'] or old['tiny'])
    surfaces = []
    for m in mat['materials']:
        bs, = m['principled']
        images = sorted([t['image'],t['color_space'],t['packed']] for t in m['textures'])
        surfaces.append(dict(material=m['material'],images=images,roughness=bs['roughness'],
                             metallic=bs['metallic'],normal=bs['normal_linked']))
    assert surfaces==old['surfaces']


def bench(blender,scene,skill,output):
    assert scene.name=='Bedzin mill v15.blend'
    output.mkdir(exist_ok=False)
    driver = Path(__file__).with_name('plinth15.py').resolve()
    setup = ("import runpy,sys;sys.argv.append('scope');"
             f"runpy.run_path({str(driver)!r});sys.argv.pop()")
    common = [blender,'-b','--factory-startup','--disable-autoexec',scene,'--python-exit-code','1',
              '--python-expr',setup]
    samples = []
    for i,order in enumerate(('AB','BA','AB')):
        folder = output/str(i)
        folder.mkdir()
        timing = {}
        def invoke(name,extra):
            with (folder/(name+'.log')).open('xb') as f:
                start = time.perf_counter()
                subprocess.run(common+extra,stdout=f,stderr=subprocess.STDOUT,check=True)
                timing[name] = time.perf_counter()-start
        for method in order:
            if method=='A':
                invoke('old',['-P',__file__,'--','previous',folder/'old.json'])
            else:
                for kind in ('geometry','material'):
                    budget = ['--closed','--max-tris','140000'] if kind=='geometry' else []
                    invoke(kind,['-P',skill/'scripts'/(kind+'_qa.py'),'--','--collection','QA15',
                                 '--out',folder/(kind+'.json'),*budget])
        compare(folder)
        timing['pair'] = timing['geometry']+timing['material']
        print('PAIR',i,timing,flush=True)
        samples.append(timing)
    control = []
    for i in range(3):
        with (output/('control'+str(i)+'.log')).open('xb') as f:
            start = time.perf_counter()
            subprocess.run(common,stdout=f,stderr=subprocess.STDOUT,check=True)
            control.append(time.perf_counter()-start)
    (output/'control.json').write_text(json.dumps(control),'utf8')
    print('CONTROL',statistics.median(control),flush=True)
    median = {k:statistics.median(s[k] for s in samples) for k in samples[0]}
    print('MEDIAN',median,flush=True)
    (output/'times.json').write_text(json.dumps(dict(samples=samples,median=median),indent=2),'utf8')


if __name__=='__main__':
    if sys.argv[-2]=='previous':
        previous_qa(Path(sys.argv[-1]))
    else:
        bench(*map(Path,sys.argv[1:]))
