"""Preserve the old actions and camera. Only the lip and inner combs get a new control."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from valve import *
from out import export
def main(w,folder):
    out=w/folder;out.mkdir(exist_ok=False)
    s,r,parts,o=mount(w)
    model.actions(r,model.LENGTHS)
    model.activate(r,'Spit')
    light.lighting(s,1080,22)
    light.aim(s,35,18,2.1)
    s.render.filepath='//takes/Valve-'
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active
            sp.overlay.show_overlays=False
            sp.shading.type='SOLID';sp.shading.color_type='TEXTURE'
            sp.shading.studio_light='paint.sl'
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=4
    for ob in s.objects:ob.select_set(ob==r)
    text=bpy.data.texts.new('О пробе')
    text.write("""Плевун · проба пяти лопастей. Показано действие Spit (1–217).
Пробел запускает анимацию. Управление — свойство Petals кости Valve.
Оно меняет одновременно край зева и положение зубных гребней.
Вдох и раскрытие 14–80, начало выброса 91, сужение до 106.
Мешки и старые позы тела сохранены. Выбор света и окраски отложен.
""")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Valve.blend'),compress=True)
    export(out,r,True)
def validate(w,folder):
    out=w/folder
    s=bpy.context.scene
    rig=bpy.data.objects['Spitter']
    objects={ob.name:ob for ob in s.objects if ob.type=='MESH'}
    faces={k:[tuple(p.vertices) for p in ob.data.polygons]for k,ob in objects.items()}
    from collections import Counter
    for k in ('Body','Teeth'):
        edges=Counter((a,b)for face in faces[k]for a,b in zip(face,face[1:]+face[:1]))
        assert all(m==1 and edges[b,a]==1 for (a,b),m in edges.items())
    records={}
    for name,n in model.LENGTHS.items():
        model.activate(rig,name)
        errors=[];controls=[];dev=0.
        for f in range(n+1):
            s.frame_set(f+1)
            g=bpy.context.evaluated_depsgraph_get()
            mesh={k:model.evaluated(ob,g) for k,ob in objects.items()}
            t={k:check.tree(x,faces[k]) for k,x in mesh.items()}
            errors_here=[]
            for key in ('Body','Teeth'):
                hits=check.hits(t[key],faces[key])
                if hits:errors_here.append([key,len(hits),hits[0]])
                k=objects[key].data.shape_keys.key_blocks['Petals']
                dev=max(dev,abs(k.value-openness(name,f)))
            if len(set(j//15 for _,j in t['Body'].overlap(t['Teeth'])))!=60:errors_here.append('loose')
            for k in ('Bellows.L','Bellows.R','Hood.L','Hood.R'):
                if t['Teeth'].overlap(t[k]):errors_here.append(k+' x teeth')
                h=t['Body'].overlap(t[k])
                if k.startswith('Bellows') and h:errors_here.append(k+' x Body')
                if any(i>N*(CUT+1) for i,j in h):errors_here.append(k+' x lip')
            if errors_here:errors.append((f,errors_here))
            controls.append([f,float(objects['Body'].data.shape_keys.key_blocks['Petals'].value)])
        records[name]=dict(errors=errors,frames=n+1,dev=dev,opening=controls)
        print(name,len(errors),errors[:1],round(dev,6),flush=True)
    (out/'contacts.json').write_text(json.dumps(records))
    assert all(not c['errors']and c['dev']<.0002 for c in records.values())
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    (validate if 'check'in args else main)(Path(args[0]),args[1])
