"""Проверка сетки и развёртка ворот v05 и v06."""
import hashlib
import numpy as np


def read(items, key, width, dtype=np.float32):
    data = np.empty(len(items)*width, dtype)
    items.foreach_get(key, data)
    return data.reshape(-1, width)


def mesh_report(o):
    m = o.data
    m.calc_loop_triangles()
    p = read(m.vertices, 'co', 3)
    loops = read(m.loops, 'vertex_index', 1, np.int32).ravel()
    tri = read(m.loop_triangles, 'loops', 3, np.int32)
    starts = read(m.polygons, 'loop_start', 1, np.int32).ravel()
    mats = read(m.polygons, 'material_index', 1, np.int32).ravel()
    normals = read(m.corner_normals, 'vector', 3)
    assert len(normals) == len(loops) and np.isfinite(p).all()
    # Считаем обход каждого ребра по углам исходных полигонов.
    edges = read(m.loops, 'edge_index', 1, np.int32).ravel()
    dest = np.roll(loops, -1)
    dest[np.roll(starts, -1)-1] = loops[starts]
    count = np.bincount(edges, minlength=len(m.edges))
    balance = np.bincount(edges, np.where(dest > loops, 1, -1), minlength=len(count))
    a, b, c = p.astype(float)[loops[tri]].transpose(1, 0, 2)
    cross = np.cross(b-a, c-a)
    area = np.linalg.norm(cross, axis=1)/2
    slots = [slot.material.name if slot.material else None for slot in o.material_slots]
    valid = [i for i, name in enumerate(slots) if name]
    digest = hashlib.sha256()
    for data in (p, loops, starts, tri, mats, normals, edges):
        digest.update(data.tobytes())
    result = dict(vertices=len(p), faces=len(mats), triangles=len(tri),
                  signature=digest.hexdigest(), slots=slots,
                  materials={str(i): int((mats == i).sum()) for i in np.unique(mats)},
                  invalid_material=int((~np.isin(mats, valid)).sum()),
                  loose_vertices=len(p)-len(np.unique(loops)),
                  loose_edges=int((count == 0).sum()), boundary=int((count == 1).sum()),
                  multi=int((count > 2).sum()), winding=int(((count == 2) & (balance != 0)).sum()),
                  tiny=int((area <= 1e-12).sum()),
                  bad_normals=int((~np.isclose(np.linalg.norm(normals, axis=1), 1, atol=1e-4)).sum()),
                  reversed_corners=int((np.einsum('ij,ikj->ik', cross, normals[tri]) < -1e-12).sum()),
                  uv={})
    for layer in m.uv_layers:
        uv = read(layer.uv, 'vector', 2)
        u, v, w = uv.astype(float)[tri].transpose(1, 0, 2)
        x, y = (v-u).T
        r, t = (w-u).T
        det = (x*t-y*r)/2
        result['uv'][layer.name] = dict(signature=hashlib.sha256(uv.tobytes()).hexdigest(),
            invalid=int((~np.isfinite(uv)).sum()), outside=int(((uv < 0)|(uv > 1)).any(axis=1).sum()),
            collapsed=int((abs(det) <= 1e-12).sum()), negative=int((det < -1e-12).sum()),
            coverage=float(abs(det).sum()))
        if layer.name in ('GateUV','RailUV','ShelterUV','ShedUV'):
            # Для положительно ориентированных треугольников разделяющая
            # прямая совпадает с одним из шести рёбер. Касания допустимы.
            triangles = uv.astype(float)[tri]
            lo, hi = triangles.min(axis=1), triangles.max(axis=1)
            # На кровле тысячи островов. Сравниваем только пары в общих ячейках.
            cells = {}
            for i, t0 in enumerate(triangles):
                x0,y0 = np.floor(lo[i]*128).astype(int)
                x1,y1 = np.floor(hi[i]*128).astype(int)
                candidates = set()
                for x in range(x0,x1+1):
                    for y in range(y0,y1+1):
                        cell = cells.setdefault((x,y),[])
                        candidates.update(cell)
                        cell.append(i)
                for j in candidates:
                    if (hi[j]<=lo[i]).any() or (hi[i]<=lo[j]).any():
                        continue
                    t1 = triangles[j]
                    def separated(a, b):
                        e = np.roll(a,-1,axis=0)-a
                        d = b[None,:,:]-a[:,None,:]
                        return np.any((e[:,0,None]*d[:,:,1]-e[:,1,None]*d[:,:,0]).max(axis=1) <= 1e-14)
                    assert separated(t0,t1) or separated(t1,t0), (o.name,i,j)
    return result


def unwrap(m):
    # Отдельные выпуклые брусья. Выбираем оси по самой крупной грани каждого.
    adjacent = [set() for v in m.vertices]
    for e in m.edges:
        i,j = e.vertices
        adjacent[i].add(j)
        adjacent[j].add(i)
    groups = {}
    for i in range(len(adjacent)):
        if i in groups:
            continue
        todo = [i]
        while todo:
            j = todo.pop()
            if j not in groups:
                groups[j] = i
                todo.extend(adjacent[j])
    boxes = {}
    for face in m.polygons:
        boxes.setdefault(groups[face.vertices[0]], []).append(face)
    assert len(boxes) in (4,9)
    islands = []
    for faces in boxes.values():
        face = max(faces, key=lambda f:f.area)
        corners = [m.vertices[i].co for i in face.vertices]
        x = max((a-b for a,b in zip(corners,corners[1:]+corners[:1])),key=lambda d:d.length).normalized()
        z = face.normal.copy()
        axes = [x,z.cross(x).normalized(),z]
        sides = {}
        for f in faces:
            i = max(range(3),key=lambda j:abs(axes[j].dot(f.normal)))
            sign = 1 if axes[i].dot(f.normal)>0 else -1
            u,v = axes[(i+1)%3], axes[(i+2)%3]*sign
            side = sides.setdefault((i,sign),{})
            for loop in f.loop_indices:
                p = m.vertices[m.loops[loop].vertex_index].co
                side[loop] = [p.dot(u),p.dot(v)]
        assert len(sides) == 6
        for side in sides.values():
            uv = np.array(list(side.values()))
            if np.ptp(uv[:,0]) < np.ptp(uv[:,1]):
                uv = uv[:,::-1]*[1,-1]
            uv -= uv.min(axis=0)
            islands.append((list(side),uv,*uv.max(axis=0)))
    pack(m, islands)


def pack(m, islands, pad=.025, name='GateUV', max_width=8):
    islands.sort(key=lambda i:-i[3])
    # Подбор ширины рядов с единым масштабом и запасом под фильтрацию.
    def layout(width):
        x = y = h = 0
        pos = []
        for _,_,w,d in islands:
            if x+w+pad > width:
                y += h
                x = h = 0
            pos.append([x+pad/2,y+pad/2])
            x += w+pad
            h = max(h,d+pad)
        return max(width,y+h),pos
    size, origins = min(layout(w) for w in np.linspace(max(i[2] for i in islands)+pad,max_width,401))
    layer = m.uv_layers.new(name=name)
    for (indices,uv,_,_),offset in zip(islands,origins):
        for j,point in zip(indices,(uv+offset)/size):
            layer.uv[j].vector = point
    print('PACK',m.name,len(islands),pad/size)
