// Геометрический слой лаборатории: извлечение проходимой сети из треугольной сцены.
//
// ФОРМАТ ВХОДА (только геометрия и точки приказа, без подсказок маршрута):
//   scene = {
//     triangles: [ [type, [x,y,z], [x,y,z], [x,y,z]], ... ],
//       type: 'floor' | 'wall' | 'ceiling' | 'water' | 'stairs';
//       координаты мировые, Y вверх;
//     ropes: [ [[x,y,z],[x,y,z]], ... ],   // [низ, верх] вертикальной верёвки
//     start: [x,y,z], goal: [x,y,z],       // точки приказа (опора пола)
//     party: [ {width,height,up,down,wade,rope,speed}, ... ] // необязательно здесь
//   }
// Семантика граней:
//   floor/stairs — опорные поверхности (горизонтальные, наклонные, ступени);
//   water — горизонтальная поверхность воды над дном, помеченным floor;
//   wall — вертикальные/крутые боковые препятствия;
//   ceiling — потолки и нижние грани нависающих плит (обязательны над телом).
// Класс сеток: замкнутые по бокам сцены, независимые уровни разнесены по высоте
// больше MAX_STEP (0.26 м) либо разделены стенами; полы/ступени не перекрывают
// друг друга на одной высоте. Сетка сэмплирования 0.18 м, слияние 0.07 м:
// ширина измеряется как 2*min расстояние до стен в поясе ног/корпуса (консервативно),
// высота — лучом вверх по всем не-водным граням, уклон — по перепаду высот узлов,
// глубина воды — от поверхности water до опоры, верёвка — по концам и зазорам.
//
// ФОРМАТ ВЫХОДА buildWorld(scene):
//   { nodes:[[x,y,z],...], edges:[[from,to,kind,width,headroom,depth,known],...],
//     start, goal, startPoint, goalPoint, ropes, model, triangles }
//   nodes/edges сразу пригодны для compile({nodes,edges}) из solver.mjs.
// model — геометрические запросы для motion.mjs: supportAt, headroomAt,
//   waterDepthAt, obstacleClearance, wallClearance и др.

export const GRID = 0.18;
export const MERGE = 0.07;
export const MAX_DXZ = 0.32;
export const MAX_STEP = 0.26;

const TYPE_ID = { floor: 0, wall: 1, ceiling: 2, water: 3, stairs: 4 };
const TYPE_NAME = ['floor', 'wall', 'ceiling', 'water', 'stairs'];

function cross(ax, ay, az, bx, by, bz) {
  return [ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx];
}

function clipY(poly, yb, keepAbove) {
  if (poly.length === 0) return poly;
  const out = [];
  const n = poly.length;
  for (let i = 0; i < n; i++) {
    const p = poly[i];
    const q = poly[(i + 1) % n];
    const pin = keepAbove ? p[1] >= yb - 1e-9 : p[1] <= yb + 1e-9;
    const qin = keepAbove ? q[1] >= yb - 1e-9 : q[1] <= yb + 1e-9;
    if (pin && qin) {
      out.push(q);
    } else if (pin && !qin) {
      const t = (yb - p[1]) / (q[1] - p[1]);
      out.push([p[0] + t * (q[0] - p[0]), yb, p[2] + t * (q[2] - p[2])]);
    } else if (!pin && qin) {
      const t = (yb - p[1]) / (q[1] - p[1]);
      out.push([p[0] + t * (q[0] - p[0]), yb, p[2] + t * (q[2] - p[2])]);
      out.push(q);
    }
  }
  return out;
}

function distPointSeg2(px, pz, ax, az, bx, bz) {
  const dx = bx - ax;
  const dz = bz - az;
  const l2 = dx * dx + dz * dz;
  let t = 0;
  if (l2 > 1e-18) {
    t = ((px - ax) * dx + (pz - az) * dz) / l2;
    if (t < 0) t = 0;
    else if (t > 1) t = 1;
  }
  const cx = ax + t * dx - px;
  const cz = az + t * dz - pz;
  return Math.sqrt(cx * cx + cz * cz);
}

function distToProjectedPoly(poly, px, pz) {
  const n = poly.length;
  if (n === 0) return Infinity;
  if (n === 1) {
    const dx = poly[0][0] - px;
    const dz = poly[0][2] - pz;
    return Math.sqrt(dx * dx + dz * dz);
  }
  let inside = false;
  if (n >= 3) {
    let area2 = 0;
    for (let i = 0; i < n; i++) {
      const a = poly[i];
      const b = poly[(i + 1) % n];
      area2 += a[0] * b[2] - b[0] * a[2];
    }
    let pos = Math.abs(area2) > 1e-9;
    let neg = Math.abs(area2) > 1e-9;
    for (let i = 0; i < n; i++) {
      const a = poly[i];
      const b = poly[(i + 1) % n];
      const cr = (b[0] - a[0]) * (pz - a[2]) - (b[2] - a[2]) * (px - a[0]);
      if (cr < -1e-9) pos = false;
      if (cr > 1e-9) neg = false;
    }
    inside = pos || neg;
  }
  if (inside) return 0;
  let best = Infinity;
  for (let i = 0; i < n; i++) {
    const a = poly[i];
    const b = poly[(i + 1) % n];
    const d = distPointSeg2(px, pz, a[0], a[2], b[0], b[2]);
    if (d < best) best = d;
  }
  return best;
}

function triClearInBand(t, px, pz, lo, hi, limit) {
  if (t.maxY < lo - 1e-9 || t.minY > hi + 1e-9) return Infinity;
  if (limit !== undefined) {
    const dx = px < t.minX ? t.minX - px : (px > t.maxX ? px - t.maxX : 0);
    const dz = pz < t.minZ ? t.minZ - pz : (pz > t.maxZ ? pz - t.maxZ : 0);
    if (dx * dx + dz * dz >= limit * limit) return Infinity;
  }
  let poly = [t.a, t.b, t.c];
  poly = clipY(poly, lo, true);
  if (poly.length === 0) return Infinity;
  poly = clipY(poly, hi, false);
  if (poly.length === 0) return Infinity;
  return distToProjectedPoly(poly, px, pz);
}

function prepareTriangles(raw) {
  const tris = [];
  for (let i = 0; i < raw.length; i++) {
    const r = raw[i];
    if (!Array.isArray(r) || r.length < 4) continue;
    const ti = TYPE_ID[r[0]];
    if (ti === undefined) continue;
    const a = r[1], b = r[2], c = r[3];
    const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const ac = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const nrm = cross(ab[0], ab[1], ab[2], ac[0], ac[1], ac[2]);
    const nlen = Math.hypot(nrm[0], nrm[1], nrm[2]);
    const nx = nlen > 1e-12 ? nrm[0] / nlen : 0;
    const ny = nlen > 1e-12 ? nrm[1] / nlen : 0;
    const nz = nlen > 1e-12 ? nrm[2] / nlen : 0;
    const minX = Math.min(a[0], b[0], c[0]);
    const maxX = Math.max(a[0], b[0], c[0]);
    const minY = Math.min(a[1], b[1], c[1]);
    const maxY = Math.max(a[1], b[1], c[1]);
    const minZ = Math.min(a[2], b[2], c[2]);
    const maxZ = Math.max(a[2], b[2], c[2]);
    const denom = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2]);
    tris.push({
      idx: tris.length, type: ti, typeName: TYPE_NAME[ti],
      a: [a[0], a[1], a[2]], b: [b[0], b[1], b[2]], c: [c[0], c[1], c[2]],
      nx, ny, nz, minX, maxX, minY, maxY, minZ, maxZ,
      denom, projArea: Math.abs(denom),
      walkable: (ti === 0 || ti === 4) && Math.abs(ny) > 0.25,
      horiz: Math.abs(ny) > 0.05 && Math.abs(denom) > 1e-10,
    });
  }
  return tris;
}

function baryY(t, x, z) {
  const { a, b, c, denom } = t;
  if (Math.abs(denom) < 1e-14) return null;
  const w0 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / denom;
  const w1 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / denom;
  const w2 = 1 - w0 - w1;
  if (w0 < -1e-7 || w1 < -1e-7 || w2 < -1e-7) return null;
  return { y: w0 * a[1] + w1 * b[1] + w2 * c[1], w0, w1, w2 };
}

function makeModel(tris, ropeData) {
  const walkTris = tris.filter((t) => t.walkable);
  const floorOnly = walkTris.filter((t) => t.type === 0);
  const wallTris = tris.filter((t) => t.type === 1);
  const waterTris = tris.filter((t) => t.type === 3 && Math.abs(t.ny) > 0.5);
  // Препятствия для цилиндрического тела: стены и перекрытия (включая нижние
  // грани нависающих плит). Полы/ступени — опора, а не боковые препятствия.
  const obsTris = tris.filter((t) => t.type === 1 || t.type === 2);

  function wallClearance(px, pz, lo, hi, cap = 50) {
    let best = cap;
    for (let i = 0; i < wallTris.length; i++) {
      const d = triClearInBand(wallTris[i], px, pz, lo, hi, best);
      if (d < best) best = d;
    }
    return best;
  }

  function supportAt(px, pz, yRef, below = 0.45, above = 0.55, onlyFloor = false) {
    const list = onlyFloor ? floorOnly : walkTris;
    let best = null;
    let bestDiff = Infinity;
    for (let i = 0; i < list.length; i++) {
      const t = list[i];
      if (px < t.minX - 1e-7 || px > t.maxX + 1e-7 || pz < t.minZ - 1e-7 || pz > t.maxZ + 1e-7) continue;
      const hit = baryY(t, px, pz);
      if (!hit) continue;
      const diff = hit.y - yRef;
      if (diff < -below || diff > above) continue;
      const ad = Math.abs(diff);
      if (ad < bestDiff) {
        bestDiff = ad;
        best = { y: hit.y, type: t.type, typeName: t.typeName, tri: t };
      }
    }
    return best;
  }

  function headroomAt(px, pz, y) {
    let best = 50;
    for (let i = 0; i < tris.length; i++) {
      const t = tris[i];
      if (t.type === 3 || !t.horiz) continue;
      if (px < t.minX - 1e-7 || px > t.maxX + 1e-7 || pz < t.minZ - 1e-7 || pz > t.maxZ + 1e-7) continue;
      const hit = baryY(t, px, pz);
      if (!hit) continue;
      if (hit.y > y + 0.04) {
        const h = hit.y - y;
        if (h < best) best = h;
      }
    }
    return best;
  }

  function waterDepthAt(px, pz, yFloor) {
    let best = 0;
    for (let i = 0; i < waterTris.length; i++) {
      const t = waterTris[i];
      if (px < t.minX - 1e-7 || px > t.maxX + 1e-7 || pz < t.minZ - 1e-7 || pz > t.maxZ + 1e-7) continue;
      const hit = baryY(t, px, pz);
      if (!hit) continue;
      const d = hit.y - yFloor;
      if (d > 0.02 && d > best) best = d;
    }
    return best;
  }

  // Горизонтальный зазор от вертикальной оси тела до препятствий (стены, потолки,
  // нижние грани нависающих плит) в вертикальном диапазоне [y+lo, y+hi].
  function obstacleClearance(px, pz, y, height, opts = {}) {
    const lo = y + (opts.lo !== undefined ? opts.lo : 0.05);
    const hi = y + (opts.hi !== undefined ? opts.hi : height - 0.02);
    if (hi <= lo) return 50;
    let best = 50;
    for (let i = 0; i < obsTris.length; i++) {
      const t = obsTris[i];
      const d = triClearInBand(t, px, pz, lo, hi, best);
      if (d < best) best = d;
    }
    return best;
  }

  // Зазор на заданной высоте по всем не-водным граням (для верёвки и ствола).
  function allClearanceAtHeight(px, pz, y, height = 1.55) {
    const lo = y + 0.05;
    const hi = y + height;
    let best = 50;
    for (let i = 0; i < tris.length; i++) {
      const t = tris[i];
      if (t.type === 3) continue;
      const d = triClearInBand(t, px, pz, lo, hi, best);
      if (d < best) best = d;
    }
    return best;
  }

  return {
    tris, walkTris, wallTris, waterTris, obsTris,
    wallClearance, supportAt, headroomAt, waterDepthAt,
    obstacleClearance, allClearanceAtHeight,
    ropes: ropeData,
  };
}

function measureRope(model, low, high) {
  const dx = high[0] - low[0];
  const dz = high[2] - low[2];
  const dy = high[1] - low[1];
  if (dy < 0.6 || Math.hypot(dx, dz) > 0.25) return null;
  let width = 100;
  const steps = Math.max(8, Math.ceil(dy / 0.15));
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const yy = low[1] + dy * Math.min(1, Math.max(0, t));
    const xx = low[0] + dx * t;
    const zz = low[2] + dz * t;
    let c;
    if (i === steps) {
      // на верхней точке тело уже выходит на площадку; меряем чуть ниже
      c = model.allClearanceAtHeight(low[0] + dx * 0.97, low[2] + dz * 0.97, low[1] + dy * 0.97);
    } else {
      c = model.allClearanceAtHeight(xx, zz, yy);
    }
    if (2 * c < width) width = 2 * c;
  }
  let head = 50;
  for (let i = 0; i <= 10; i++) {
    const t = i / 10;
    const yy = low[1] + dy * t;
    const xx = low[0] + dx * t;
    const zz = low[2] + dz * t;
    const h = model.headroomAt(xx, zz, yy);
    if (h < head) head = h;
  }
  return { width, headroom: head, length: Math.hypot(dx, dy, dz) };
}

export function buildWorld(scene, options = {}) {
  if (!scene || !Array.isArray(scene.triangles)) throw new Error('mesh: scene.triangles required');
  const tris = prepareTriangles(scene.triangles);
  const model = makeModel(tris, []);
  const grid = options.grid || GRID;
  const merge = options.merge || MERGE;

  const nodes = [];
  const cellMap = new Map();
  const cs = merge;
  function addNode(x, y, z, surf, tag = null) {
    const ix = Math.floor(x / cs), iy = Math.floor(y / cs), iz = Math.floor(z / cs);
    let bestId = -1;
    let bestD2 = merge * merge;
    for (let ax = -1; ax <= 1; ax++) {
      for (let ay = -1; ay <= 1; ay++) {
        for (let az = -1; az <= 1; az++) {
          const key = (ix + ax) + ',' + (iy + ay) + ',' + (iz + az);
          const list = cellMap.get(key);
          if (!list) continue;
          for (let k = 0; k < list.length; k++) {
            const id = list[k];
            const ddx = nodes[id][0] - x, ddy = nodes[id][1] - y, ddz = nodes[id][2] - z;
            const d2 = ddx * ddx + ddy * ddy + ddz * ddz;
            if (d2 <= bestD2) {
              bestD2 = d2;
              bestId = id;
            }
          }
        }
      }
    }
    if (bestId >= 0) {
      if (surf === 'stairs' && nodes[bestId].surf === 'floor') nodes[bestId].surf = 'stairs';
      if (tag && !nodes[bestId].tag) nodes[bestId].tag = tag;
      return bestId;
    }
    const id = nodes.length;
    const node = { p: [x, y, z], surf, tag, width: 0, headroom: 0, depth: 0, rad: 0 };
    nodes.push(node);
    const key = ix + ',' + iy + ',' + iz;
    let list = cellMap.get(key);
    if (!list) {
      list = [];
      cellMap.set(key, list);
    }
    list.push(id);
    return id;
  }

  // 1. Сэмплирование проходимых треугольников пола/ступеней.
  for (let ti = 0; ti < tris.length; ti++) {
    const t = tris[ti];
    if (!t.walkable) continue;
    const surf = t.type === 4 ? 'stairs' : 'floor';
    const x0 = Math.ceil((t.minX - 1e-7) / grid) * grid;
    const z0 = Math.ceil((t.minZ - 1e-7) / grid) * grid;
    for (let x = x0; x <= t.maxX + 1e-7; x += grid) {
      for (let z = z0; z <= t.maxZ + 1e-7; z += grid) {
        const hit = baryY(t, x, z);
        if (!hit) continue;
        addNode(x, hit.y, z, surf);
      }
    }
    // центроид страхует мелкие грани (ступени, узкие площадки) при любом повороте
    const cx = (t.a[0] + t.b[0] + t.c[0]) / 3;
    const cy = (t.a[1] + t.b[1] + t.c[1]) / 3;
    const cz = (t.a[2] + t.b[2] + t.c[2]) / 3;
    addNode(cx, cy, cz, surf);
  }

  // 2. Свойства узлов: ширина до стен, высота до перекрытия, глубина воды.
  // Сначала считаем для обычных узлов, затем добавим концы верёвок.
  function computeProps(node) {
    const [x, y, z] = node.p;
    // Ширина измеряется по нижней части тела (ноги/корпус); низкие перекрытия
    // и нависающие балки выше этого пояса учитываются отдельно как headroom.
    const wc = model.wallClearance(x, z, y + 0.12, y + 1.0, 50);
    node.rad = wc;
    node.width = 2 * wc;
    node.headroom = model.headroomAt(x, z, y);
    node.depth = model.waterDepthAt(x, z, y);
  }
  for (let i = 0; i < nodes.length; i++) computeProps(nodes[i]);

  // 3. Верёвки: специальные узлы в точных концах верёвки.
  const rawRopes = Array.isArray(scene.ropes) ? scene.ropes
    : (scene.rope ? [scene.rope] : []);
  const ropeInfos = [];
  for (let ri = 0; ri < rawRopes.length; ri++) {
    const r = rawRopes[ri];
    if (!Array.isArray(r) || r.length < 2) continue;
    const low = r[0], high = r[1];
    // находим опору у нижнего конца
    let lowY = low[1];
    const supLow = model.supportAt(low[0], low[2], low[1], 0.5, 0.3, true)
      || model.supportAt(low[0], low[2], low[1], 0.5, 0.3, false);
    let lowOk = false;
    if (supLow && Math.abs(supLow.y - low[1]) <= 0.35) {
      lowY = supLow.y;
      lowOk = true;
    }
    let highY = high[1];
    const supHigh = model.supportAt(high[0], high[2], high[1], 0.25, 0.25, false);
    if (supHigh && Math.abs(supHigh.y - high[1]) <= 0.3) highY = supHigh.y;
    if (!lowOk) continue;
    const lowSurf = supLow && supLow.type === 4 ? 'stairs' : 'floor';
    const lowId = addNode(low[0], lowY, low[2], lowSurf, 'ropeLow');
    const highId = addNode(high[0], highY, high[2], 'special', 'ropeHigh');
    nodes[lowId].p[1] = lowY;
    nodes[highId].p[1] = highY;
    computeProps(nodes[lowId]);
    computeProps(nodes[highId]);
    const meas = measureRope(model, [low[0], lowY, low[2]], [high[0], highY, high[2]]);
    if (!meas) continue;
    ropeInfos.push({
      lowId, highId,
      low: [low[0], lowY, low[2]],
      high: [high[0], highY, high[2]],
      width: meas.width,
      headroom: meas.headroom,
      length: meas.length,
    });
  }

  const edges = [];
  const edgeKeys = new Set();
  function addEdge(u, v, kind, width, headroom, depth) {
    if (width < 0.04 || !(headroom > 0.05)) return;
    const key = u + ',' + v + ',' + kind;
    if (edgeKeys.has(key)) return;
    edgeKeys.add(key);
    edges.push([u, v, kind, width, headroom, depth, true]);
  }

  // 4. Рёбра между соседними узлами на поверхности.
  const hc = Math.max(MAX_DXZ, grid * 1.8);
  const xzMap = new Map();
  function xzKey(ix, iz) { return ix + ',' + iz; }
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    const ix = Math.floor(n.p[0] / hc), iz = Math.floor(n.p[2] / hc);
    const key = xzKey(ix, iz);
    let list = xzMap.get(key);
    if (!list) {
      list = [];
      xzMap.set(key, list);
    }
    list.push(i);
  }
  for (let i = 0; i < nodes.length; i++) {
    const a = nodes[i];
    if (a.tag === 'ropeHigh') continue;
    const ix = Math.floor(a.p[0] / hc), iz = Math.floor(a.p[2] / hc);
    for (let ax = -1; ax <= 1; ax++) {
      for (let az = -1; az <= 1; az++) {
        const list = xzMap.get(xzKey(ix + ax, iz + az));
        if (!list) continue;
        for (let k = 0; k < list.length; k++) {
          const j = list[k];
          if (j <= i) continue;
          const b = nodes[j];
          if (b.tag === 'ropeHigh') continue;
          const dx = b.p[0] - a.p[0], dz = b.p[2] - a.p[2];
          const dxz = Math.hypot(dx, dz);
          if (dxz > MAX_DXZ || dxz < 1e-5) continue;
          const dy = b.p[1] - a.p[1];
          if (Math.abs(dy) > MAX_STEP) continue;
          const isStairs = a.surf === 'stairs' || b.surf === 'stairs';
          const kind = isStairs ? 'stairs' : ((a.depth > 0.02 || b.depth > 0.02) ? 'water' : 'walk');
          const mx = (a.p[0] + b.p[0]) * 0.5;
          const mz = (a.p[2] + b.p[2]) * 0.5;
          const my = (a.p[1] + b.p[1]) * 0.5;
          const lo = Math.min(a.p[1], b.p[1]) + 0.12;
          const hi = Math.max(a.p[1], b.p[1]) + 1.0;
          const midWall = model.wallClearance(mx, mz, lo, hi, 50);
          if (midWall < 0.03) continue;
          if (!isStairs) {
            // опора в середине ребра исключает мостики через провалы
            const sup = model.supportAt(mx, mz, my, 0.18, 0.18, true);
            if (!sup || Math.abs(sup.y - my) > 0.12) continue;
          } else {
            // ступени: середина должна лежать на ступени/полу рядом с линейной высотой
            const sup = model.supportAt(mx, mz, my, 0.24, 0.24, false);
            if (!sup) continue;
          }
          let midHead = model.headroomAt(mx, mz, my);
          let midDepth = 0;
          if (kind === 'water') midDepth = model.waterDepthAt(mx, mz, my);
          const width = Math.min(a.width, b.width, 2 * midWall);
          const headroom = Math.min(a.headroom, b.headroom, midHead);
          const depth = Math.max(a.depth, b.depth, midDepth);
          addEdge(i, j, kind, width, headroom, depth);
          addEdge(j, i, kind, width, headroom, depth);
        }
      }
    }
  }

  // 5. Рёбра верёвок и подходы к их концам.
  for (let ri = 0; ri < ropeInfos.length; ri++) {
    const rp = ropeInfos[ri];
    const L = nodes[rp.lowId];
    const H = nodes[rp.highId];
    addEdge(rp.lowId, rp.highId, 'rope', rp.width, rp.headroom, 0);
    addEdge(rp.highId, rp.lowId, 'rope', rp.width, rp.headroom, 0);
    for (let i = 0; i < nodes.length; i++) {
      if (i === rp.lowId || i === rp.highId) continue;
      const n = nodes[i];
      if (n.tag === 'ropeLow' || n.tag === 'ropeHigh') continue;
      const dx = n.p[0] - L.p[0], dz = n.p[2] - L.p[2];
      const dxz = Math.hypot(dx, dz);
      const dy = n.p[1] - L.p[1];
      if (dxz <= 0.62 && Math.abs(dy) <= 0.3) {
        const mx = (n.p[0] + L.p[0]) * 0.5, mz = (n.p[2] + L.p[2]) * 0.5, my = (n.p[1] + L.p[1]) * 0.5;
        const lo = Math.min(n.p[1], L.p[1]) + 0.12, hi = Math.max(n.p[1], L.p[1]) + 1.0;
        const midWall = model.wallClearance(mx, mz, lo, hi, 50);
        if (midWall < 0.05) continue;
        const kind = (n.surf === 'stairs' || L.surf === 'stairs') ? 'stairs' : (Math.abs(dy) > 0.02 ? 'walk' : 'walk');
        const width = Math.min(n.width, L.width, 2 * midWall, rp.width);
        const headroom = Math.min(n.headroom, L.headroom, model.headroomAt(mx, mz, my));
        const depth = Math.max(n.depth, L.depth);
        addEdge(i, rp.lowId, kind, width, headroom, depth);
        addEdge(rp.lowId, i, kind, width, headroom, depth);
      }
      const dxh = n.p[0] - H.p[0], dzh = n.p[2] - H.p[2];
      const dxzh = Math.hypot(dxh, dzh);
      const dyh = n.p[1] - H.p[1];
      if (dxzh <= 0.95 && Math.abs(dyh) <= 0.15) {
        const mx = (n.p[0] + H.p[0]) * 0.5, mz = (n.p[2] + H.p[2]) * 0.5, my = (n.p[1] + H.p[1]) * 0.5;
        const lo = Math.min(n.p[1], H.p[1]) + 0.12, hi = Math.max(n.p[1], H.p[1]) + 1.0;
        const midWall = model.wallClearance(mx, mz, lo, hi, 50);
        if (midWall < 0.05) continue;
        const width = Math.min(n.width, rp.width, 2 * midWall);
        const headroom = Math.min(n.headroom, H.headroom, model.headroomAt(mx, mz, my));
        const depth = Math.max(n.depth, H.depth);
        addEdge(rp.highId, i, 'walk', width, headroom, depth);
        addEdge(i, rp.highId, 'walk', width, headroom, depth);
      }
    }
  }

  // 6. Привязка start/goal к узлам.
  function snap(pt, maxHoriz = 1.3, maxVert = 0.8) {
    if (!Array.isArray(pt)) return -1;
    let best = -1;
    let bestD = Infinity;
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      if (n.tag === 'ropeHigh') continue;
      const dx = n.p[0] - pt[0], dy = n.p[1] - pt[1], dz = n.p[2] - pt[2];
      if (Math.abs(dy) > maxVert) continue;
      const dh = Math.hypot(dx, dz);
      if (dh > maxHoriz) continue;
      const d = dh * dh + dy * dy * 0.25;
      if (d < bestD) {
        bestD = d;
        best = i;
      }
    }
    return best;
  }
  const startId = snap(scene.start);
  const goalId = snap(scene.goal);

  const modelOut = makeModel(tris, ropeInfos);
  modelOut.nodes = nodes;
  modelOut.trisRaw = scene.triangles;
  modelOut.grid = grid;
  // Дополнительные удобные методы поверх модели.
  modelOut.wallDistance = (x, z, y, height = 1.7) =>
    modelOut.wallClearance(x, z, y + 0.12, y + height, 50);

  function exactEndpoint(pt, id) {
    if (id < 0 || !Array.isArray(pt)) return null;
    const p = [pt[0], pt[1], pt[2]];
    const sup = modelOut.supportAt(p[0], p[2], p[1], 0.25, 0.25, false);
    if (sup && Math.abs(sup.y - p[1]) <= 0.12) return p;
    return null;
  }

  return {
    nodes: nodes.map((n) => n.p),
    nodeInfo: nodes,
    edges,
    start: startId,
    goal: goalId,
    startPoint: exactEndpoint(scene.start, startId),
    goalPoint: exactEndpoint(scene.goal, goalId),
    ropes: ropeInfos,
    model: modelOut,
    triangles: scene.triangles,
    party: scene.party || null,
  };
}
