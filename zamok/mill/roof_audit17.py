"""Аудит скатов v16–18. Извлечение в Blender и независимая проверка по вертикали."""
import hashlib
import sys
from pathlib import Path
import numpy as np


def extract(destination=None):
    import bpy
    path = Path(bpy.data.filepath)
    ver = path.stem[-3:]
    assert path.name==f'Bedzin mill {ver}.blend'
    sha = {'v16':'d46bfd420b1696ed0ee60d143c88bbd323c00040a8399a9dc1ca48cfdbd6031e',
           'v17':'4e147b8cc0c27971c169c3b6e6b23b6a70579b2779fdeb8764a7f485d2cf7454'}
    if destination is None:
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha[ver]
        out = path.parent/'Mill-v17'/'roofs'
    else:
        assert ver=='v18' and destination==path.parent/'Mill-v18'/'roofs'
        out = destination
    out.mkdir(exist_ok=True)
    s = bpy.context.scene
    s.frame_set(1)
    dg = bpy.context.evaluated_depsgraph_get()
    obs = {o['pcg_id']:o for o in s.objects if 'pcg_id' in o}
    def read(items,prop,n,dtype='i'):
        a = np.empty(n*len(items),dtype)
        items.foreach_get(prop,a)
        return a.reshape(-1,n)
    for k in ('mill.house','mill.gallery','mill.hoist','miller_home.cross_log',
              'miller_home.long_log','miller_home.cross_roof','miller_home.long_roof',
              'miller_home.porch','grain_store','grain_store.loft','flour_store',
              'flour_store.canopy','utility_shed','cart_shelter'):
        ob = obs[k].evaluated_get(dg)
        m = ob.data
        mat = np.array(obs[k.split('.')[0]].matrix_world.inverted()@ob.matrix_world)
        xyz = read(m.vertices,'co',3,'f')@mat[:3,:3].T + mat[:3,3]
        f = read(m.loop_triangles,'vertices',3)
        slot = read(m.loop_triangles,'material_index',1).ravel()
        names = [m.materials[i].name for i in range(len(m.materials))]
        print(k,len(f),[(i,names[i],count.item()) for i,count in enumerate(np.bincount(slot)) if count],flush=True)
        np.savez(out/(ver+'-'+k+'.npz'),v=xyz,f=f,slot=slot,names=names)
    print('EXTRACT OK',flush=True)


if __name__=='__main__' and 'bpy' in sys.modules and sys.argv[-1]!='views':
    extract()


def components(path):
    with np.load(path) as a:
        v,f,slot = a['v'],a['f'],a['slot']
    labels = np.arange(len(v))
    while True:
        old = labels.copy()
        np.minimum.at(labels,f,labels[f].min(axis=1)[:,None])
        labels = labels[labels]
        if np.array_equal(old,labels):
            break
    ids = labels[f[:,0]]
    return v,f,slot,ids


def pieces(path):
    v,f,slot,ids = components(path)
    order = np.argsort(ids)
    keys,starts = np.unique(ids[order],return_index=True)
    for k,index in zip(keys,np.split(order,starts[1:])):
        p = v[f[index]]
        lo,hi = p.min(axis=(0,1)),p.max(axis=(0,1))
        if hi[2]>1.7:
            yield int(k),p,lo,hi,tuple(int(i) for i in np.unique(slot[index]))


if __name__=='__main__' and 'bpy' not in sys.modules and sys.argv[-1]=='list':
    from collections import Counter
    for path in sorted(Path(sys.argv[-2]).glob('v17-*.npz')):
        items = Counter((s,len(p)) for _,p,lo,hi,s in pieces(path) if hi[2]>2.0)
        print(path.stem,items.most_common(14))

# Геометрия после модификаторов, в системе своего здания. Вложенные крыши
# должны заслонять нижние, иначе у примыканий видны ложные выступы.
groups = {
    'mill': ('mill.house','mill.gallery','mill.hoist'),
    'home': ('miller_home.cross_roof','miller_home.long_roof','miller_home.porch',
             'miller_home.cross_log','miller_home.long_log'),
    'grain': ('grain_store.loft','grain_store'),
    'flour': ('flour_store.canopy','flour_store'),
    'shed': ('utility_shed',), 'cart': ('cart_shelter',)
}


def cover(key,n,s,lo,hi):
    x,y,z = hi-lo
    if key=='mill.house' and s==(2,) and n==20:
        return 'mill'
    if key in ('mill.gallery','mill.hoist') and s==(1,2) and n in (44,108) and hi[2]>1.9:
        return key.split('.')[1]
    if key=='grain_store.loft' and s==(0,) and n==28 and x>1:
        return 'grain'
    if key=='flour_store.canopy' and s==(2,):
        return 'awning' if y>.8 else 'flour'
    if key.startswith('miller_home.') and s==(2,):
        return key.split('.')[1].split('_')[0]
    if key in ('cart_shelter','utility_shed') and s==(2,):
        return 'cart' if key=='cart_shelter' else 'shed'
    return ''


def paint(height,labels,origin,step,p,number):
    # Верхний Z и индекс детали в каждой пробе XY. Координаты в метрах.
    t = p.copy()
    t[:,:,:2] = (t[:,:,:2]-origin)/step
    start = np.maximum(0,np.ceil(t[:,:,:2].min(axis=1)).astype(int))
    end = np.minimum(height.shape[::-1],np.floor(t[:,:,:2].max(axis=1)).astype(int)+1)
    for ((x,y,z),(u,v,w),(r,s,h)),(i,j),(a,b) in zip(t,start,end):
        if a<=i or b<=j:
            continue
        u,v,w,r,s,h = u-x,v-y,w-z,r-x,s-y,h-z
        det = u*s-v*r
        if abs(det)<1e-10:
            continue
        X = np.arange(i,a)-x
        for line in range(j,b,128):
            stop = min(b,line+128)
            Y = np.arange(line,stop)[:,None]-y
            m = (X*s-Y*r)/det
            n = (Y*u-X*v)/det
            A = height[line:stop,i:a]
            Z = z+w*m+h*n
            pick = (m>=-1e-9)&(n>=-1e-9)&(m+n<=1+1e-9)&(Z>A)
            np.copyto(A,Z,where=pick)
            labels[line:stop,i:a][pick] = number


def run(folder,group,ver,mm):
    import json
    from collections import Counter
    step = mm/1000
    data = []
    roofs = Counter()
    for key in groups[group]:
        file = folder/(ver+'-'+key+'.npz')
        for k,p,lo,hi,s in pieces(file):
            tag = cover(key,len(p),s,lo,hi)
            if tag:
                roofs[tag] += 1
            data.append((key,k,p,lo,hi,s,tag))
    print(group,ver,roofs,flush=True)
    lo = np.min([a[3] for a in data if a[-1]],axis=0)
    hi = np.max([a[4] for a in data if a[-1]],axis=0)
    lo[:2] = np.floor(lo[:2]*10)/10
    shape = np.ceil((hi[:2]-lo[:2])/step).astype(int)[::-1]
    origin = lo[:2]+step*.5
    roof,other = np.full((2,*shape),-100.,dtype='f')
    rid,oid = np.zeros((2,*shape),dtype='i')
    for num,(_,_,p,_,high,_,tag) in enumerate(data,1):
        if high[2]<lo[2]:
            continue
        tris = p[p[:,:,2].max(axis=1)>=lo[2]]
        paint(roof if tag else other,rid if tag else oid,origin,step,tris,num)
    # Отдельные записи для каждой видимой детали и каждого покрытия.
    from scipy.ndimage import minimum_filter
    inner = minimum_filter(roof,size=3)>-99
    name = folder/f'{ver}-{group}-{mm}'
    tags = np.array(['']+[q[-1] for q in data])
    rows = []
    ys,xs = np.where((rid!=0)&(other>roof+.0001))
    hits = oid[ys,xs]
    for num in np.unique(hits):
        key,k,p,a,b,s,_ = data[num-1]
        js,is_ = ys[hits==num],xs[hits==num]
        surfaces = tags[rid[js,is_]]
        for layer in np.unique(surfaces):
            keep = surfaces==layer
            y,x = js[keep],is_[keep]
            dh = (other[y,x]-roof[y,x])*1000
            j = dh.argmax()
            rows.append(dict(layer=str(layer),key=key,id=k,n=len(p),mat=s,
                lo=a.astype(float).round(4).tolist(),hi=b.astype(float).round(4).tolist(),samples=len(x),
                inner=int(inner[y,x].sum()),mm=round(float(dh[j]),2),
                xy=(origin+np.array([x[j],y[j]])*step).round(4).tolist()))
    name.with_suffix('.json').write_text(json.dumps(rows,indent=1),'utf8')
    np.savez(name,roof=roof,other=other,rid=rid,oid=oid,origin=origin,
             tags=tags,keys=np.array(['']+[q[0] for q in data]),ids=[-1]+[q[1] for q in data])
    print('HITS',len(rows),flush=True)


if __name__=='__main__' and 'bpy' not in sys.modules and sys.argv[-1]=='scan':
    for g in sys.argv[4:-1] or groups:
        run(Path(sys.argv[1]),g,sys.argv[2],int(sys.argv[3]))


def inspect_views(folder,ver='v17',reference=None):
    import bpy
    import json
    from mathutils import Vector
    assert not bpy.data.filepath
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'BLENDER_WORKBENCH'
    s.display.shading.color_type = 'MATERIAL'
    s.display.shading.light = 'STUDIO'
    s.display.shading.show_cavity = True
    s.display.shading.cavity_type = 'BOTH'
    s.display.shading.show_object_outline = False
    s.view_settings.view_transform = 'Standard'
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage = 1440,900,100
    cam = bpy.data.objects.new('Review',bpy.data.cameras.new('Review'))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.type = 'ORTHO'
    mats = []
    for label,rgb in [('Frame',(.36,.29,.21)),('Roof',(.23,.25,.27)),
                      ('Gable',(.97,.08,.019)),('Check',(1.,.51,.02))]:
        m = bpy.data.materials.new(label)
        m.diffuse_color = (*rgb,1)
        mats.append(m)
    views = {
        'home':[('home',(-3.12,-.2,4.35),(-10,1,7),11.9),
                ('boards',(-4.4,-4.05,5.04),(-10,1,8),3.7),
                ('long',(5.5,1.3,4.06),(1,-5,9),7.4),
                ('eave',(-5.96,-2.86,3.15),(-3,0,9),1.25),
                ('porch',(2.54,-2.55,2.52),(1,-5,8),1.2)],
        'mill':[('mill',(-3.93,3.11,3.15),(-5,2,7),1.58),
                ('joint',(1.70,-3.03,5.26),(0,0,10),.57),
                ('gallery',(4.06,-4.24,2.8),(2,-2,10),1.44),
                ('hoist',(.59,-5.75,5.11),(-4,-2,9),1.6)],
        'grain':[('grain',(1.86,-2.4,4.47),(6,2,7),4.6)],
        'flour':[('flour',(2.8,-1.23,3.61),(-1,-6,9),3.7),
                 ('awning',(0,-2.97,2.33),(0,-5,9),6.2)],
        'cart':[('cart-seam',(-3.175,-2.069,2.82),(0,0,10),.32),('cart',(0,0,3.35),(-1,-2,9),8.6)],
        'shed':[('shed-seam',(-.479,1.315,2.75),(0,0,10),.34),('shed',(0,0,3.14),(-1,-2,9),7.8)]}
    for group,shots in views.items():
        rows = json.loads(((reference or folder)/f'v17-{group}-2.json').read_text('utf8'))
        obs = []
        for key in groups[group]:
            file = folder/(ver+'-'+key+'.npz')
            v,f,slot,ids = components(file)
            mesh = bpy.data.meshes.new(key)
            mesh.from_pydata(v.tolist(),[],f.tolist())
            col = np.zeros(len(v),'i')
            for k,p,a,b,slt in pieces(file):
                if cover(key,len(p),slt,a,b):
                    col[k] = 1
            for r in rows:
                if r['key']!=key:
                    continue
                if gable(r) or (key=='mill.house' and r['n'] in (72,3168,3264)):
                    col[r['id']] = 2
                if (key,r['id']) in [('miller_home.porch',56),('mill.hoist',4242),
                                     ('mill.hoist',3178),('mill.gallery',2928),
                                     ('miller_home.cross_roof',800),('cart_shelter',3800),
                                     ('utility_shed',31820)]:
                    col[r['id']] = 3
            for mat in mats:
                mesh.materials.append(mat)
            mesh.polygons.foreach_set('material_index',col[ids])
            ob = bpy.data.objects.new(key,mesh)
            s.collection.objects.link(ob)
            obs.append(ob)
        for label,target,axis,width in shots:
            cam.location = Vector(target)+Vector(axis)*2
            cam.rotation_euler = (-Vector(axis)).to_track_quat('-Z','Y').to_euler()
            cam.data.ortho_scale = width
            s.render.filepath = str(folder/(label+'.png'))
            bpy.ops.render.render(write_still=True)
        for ob in obs:
            bpy.data.objects.remove(ob,do_unlink=True)


def gable(row):
    return row['n']==28 and row['mat']==[0] and row['layer'] in ('grain','cross','long','flour')


if __name__=='__main__' and 'bpy' in sys.modules and sys.argv[-1]=='views':
    inspect_views(Path(sys.argv[-2]))

def summary(folder):
    import json
    from collections import Counter
    for path in folder.glob('v17-*.npz'):
        # Имена исходных объектов отличаются от файлов проекций.
        if path.stem[4:] not in sum(groups.values(),()):
            continue
        with np.load(path) as a,np.load(path.with_name('v16'+path.name[3:])) as b:
            same = all(np.array_equal(a[field],b[field]) for field in a)
            assert same==(path.stem[4:] not in ('mill.gallery','mill.hoist')),path
    for group in groups:
        rows = json.loads((folder/f'v17-{group}-2.json').read_text('utf8'))
        for layer in ('cross','long','grain','flour'):
            boards = [r for r in rows if gable(r) and r['layer']==layer]
            if boards:
                print(layer,len(boards),'above 5 mm',sum(r['mm']>=5 for r in boards),
                      'peak mm',max(r['mm'] for r in boards))
    # Сравнение по типу и габаритам деталей. Смена фасок меняет индексы.
    for ver in ('v16','v17'):
        rows = json.loads((folder/f'{ver}-mill-2.json').read_text('utf8'))
        print(ver,Counter((r['layer'],r['key'],r['n']) for r in rows
                          if r['key']=='mill.house' and r['layer']=='mill' and 1 in r['mat']))
        if ver=='v16':
            before = rows
    def signature(r):
        return r['layer'],r['key'],r['n'],tuple(r['mat']),tuple(r['lo']),tuple(r['hi'])
    old,new = [Counter(map(signature,records)) for records in (before,rows)]
    print('Mill candidate surface pairs',sum((old&new).values()),sum(old.values()),sum(new.values()))


if __name__=='__main__' and 'bpy' not in sys.modules and sys.argv[-1]=='summary':
    summary(Path(sys.argv[1]))


def review18(folder):
    """Сводка двух сканирований с одной сеткой проб. Прямоугольники внутри свесов."""
    import json
    from collections import Counter
    windows = {'cart':[(-3.58,3.58,-2.36,2.36)], 'shed':[(-2.70,2.70,-2,2.25)],
               'mill':[(4.42,6.6,-4.8,2.1),(-.70,3.19,-5.7,-3.74)]}
    old = folder.parent.parent/'Mill-v17'/'roofs'
    for key in sum(groups.values(),()):
        with np.load(old/f'v17-{key}.npz') as a, np.load(folder/f'v18-{key}.npz') as b:
            for field in ('f','slot','names'):
                assert np.array_equal(a[field],b[field]),(key,field)
            for func in (np.min,np.max):
                assert np.allclose(func(a['v'],0),func(b['v'],0),rtol=0,atol=1e-6),key
    origins = {}
    for ver,root in [('v17',old),('v18',folder)]:
        total = holes = 0
        hits = Counter()
        for group in groups:
            base = root/f'{ver}-{group}-2'
            rows = json.loads(base.with_suffix('.json').read_text('utf8'))
            for r in rows:
                if gable(r):
                    hits[r['layer']] += 1
                elif r['key']=='mill.house' and r['layer']=='mill' and r['mat']==[1]:
                    hits['caps'] += 1
                elif r['layer']=='porch':
                    hits['porch'] += 1
                elif group in ('cart','shed') and r['mat']==[1,5]:
                    hits[group] += 1
            if group not in windows:
                continue
            with np.load(base.with_suffix('.npz')) as grid:
                origin,roof = grid['origin'],grid['roof']
                assert np.array_equal(origin,origins.setdefault(group,origin)),group
                x,y = origin
                for a,b,c,d in windows[group]:
                    patch = roof[int((c-y)*500):int((d-y)*500),int((a-x)*500):int((b-x)*500)]
                    assert patch.size>0
                    count = int((patch<-99).sum())
                    print(ver,group,patch.size,count)
                    total += patch.size
                    holes += count
        print(ver,hits,'gaps',holes,'of',total)
        if ver=='v18':
            assert not hits and not holes


if __name__=='__main__' and 'bpy' not in sys.modules and sys.argv[-1]=='review18':
    review18(Path(sys.argv[1]))
