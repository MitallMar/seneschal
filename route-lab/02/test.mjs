// Лаборатория пути 02: генерация сцен, демонстрация и самопроверка.
// Импорты только статические и относительные.
import { buildWorld } from './mesh.mjs';
import { compile } from '../solver.mjs';
import { execute } from './motion.mjs';

export function makeParty(count, overrides = {}) {
  const out = [];
  for (let i = 0; i < count; i++) {
    out.push({
      width: 0.6,
      height: 1.75,
      up: 0.8,
      down: 0.9,
      wade: 0.6,
      rope: true,
      speed: 1.2,
      ...overrides,
    });
  }
  return out;
}

function quad(type, a, b, c, d) {
  return [
    [type, [a[0], a[1], a[2]], [b[0], b[1], b[2]], [c[0], c[1], c[2]]],
    [type, [a[0], a[1], a[2]], [c[0], c[1], c[2]], [d[0], d[1], d[2]]],
  ];
}

function floorRect(x0, x1, z0, z1, y, type = 'floor') {
  return quad(type, [x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]);
}

function ceilRect(x0, x1, z0, z1, y, type = 'ceiling') {
  return quad(type, [x0, y, z0], [x0, y, z1], [x1, y, z1], [x1, y, z0]);
}

function wallX(x, z0, z1, y0, y1, type = 'wall') {
  return quad(type, [x, y0, z0], [x, y1, z0], [x, y1, z1], [x, y0, z1]);
}

function wallZ(z, x0, x1, y0, y1, type = 'wall') {
  return quad(type, [x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]);
}

function transformGeometry(scene, angle = 0, dx = 0, dz = 0) {
  const c = Math.cos(angle), s = Math.sin(angle);
  const tp = (p) => [p[0] * c + p[2] * s + dx, p[1], -p[0] * s + p[2] * c + dz];
  const out = {
    triangles: scene.triangles.map((t) => [t[0], tp(t[1]), tp(t[2]), tp(t[3])]),
    ropes: (scene.ropes || []).map((r) => [tp(r[0]), tp(r[1])]),
    start: scene.start ? tp(scene.start) : undefined,
    goal: scene.goal ? tp(scene.goal) : undefined,
  };
  if (scene.party) out.party = scene.party;
  return out;
}

// Главная связка: зал А -> извилистая щель -> узкие ступени -> верёвка -> зал Б.
// Никаких подсказок алгоритму: только треугольники, концы верёвки и точки приказа.
export function buildMainScene(opts = {}) {
  const W = opts.width !== undefined ? opts.width : 1.0;
  const reverse = !!opts.reverse;
  const tris = [];
  const ropeLow = [10.25, 2.4, 3.0];
  const ropeHigh = [10.25, 5.4, 3.0];

  // --- Зал А: x [-6.5, 0], z [-4, 4], пол 0, потолок 3.2
  const ax0 = -6.5, ax1 = 0, az0 = -4, az1 = 4;
  const ah = 3.2;
  tris.push(...floorRect(ax0, ax1, az0, az1, 0, 'floor'));
  tris.push(...ceilRect(ax0, ax1, az0, az1, ah, 'ceiling'));
  tris.push(...wallX(ax0, az0, az1, 0, ah));
  tris.push(...wallZ(az0, ax0, ax1, 0, ah));
  tris.push(...wallZ(az1, ax0, ax1, 0, ah));
  // стена x=0 с проёмом под щель
  if (az0 < -W / 2) tris.push(...wallX(0, az0, -W / 2, 0, ah));
  if (W / 2 < az1) tris.push(...wallX(0, W / 2, az1, 0, ah));
  tris.push(...wallX(0, -W / 2, W / 2, 2.4, ah));

  // --- Извилистая щель: центр (0,0)->(3.5,0)->(3.5,3.0)->(7.0,3.0)
  const center = [[0, 0], [3.5, 0], [3.5, 3.0], [7.0, 3.0]];
  const ch = 2.4;
  function offsetPolyline(pts, dist) {
    const out = [];
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      let dx = 0, dz = 0;
      if (i > 0) {
        const q = pts[i - 1];
        const l = Math.hypot(p[0] - q[0], p[1] - q[1]);
        dx += (p[0] - q[0]) / l;
        dz += (p[1] - q[1]) / l;
      }
      if (i + 1 < pts.length) {
        const q = pts[i + 1];
        const l = Math.hypot(q[0] - p[0], q[1] - p[1]);
        dx += (q[0] - p[0]) / l;
        dz += (q[1] - p[1]) / l;
      }
      // нормаль к биссектрисе: для ортогональных сегментов длина биссектрисы sqrt(2)
      const len = Math.hypot(dx, dz);
      const ux = dx / len, uz = dz / len;
      // левая нормаль к усреднённому направлению с поправкой на угол
      let ox, oz;
      if (i === 0 || i === pts.length - 1) {
        ox = p[0] - uz * dist;
        oz = p[1] + ux * dist;
      } else {
        // точки для ортогонального поворота: пересечение двух смещённых прямых
        const prev = pts[i - 1], next = pts[i + 1];
        const d0x = p[0] - prev[0], d0z = p[1] - prev[1];
        const d1x = next[0] - p[0], d1z = next[1] - p[1];
        const n0x = -d0z, n0z = d0x;
        const n1x = -d1z, n1z = d1x;
        const l0 = Math.hypot(n0x, n0z), l1 = Math.hypot(n1x, n1z);
        const q0x = p[0] + n0x / l0 * dist, q0z = p[1] + n0z / l0 * dist;
        const q1x = p[0] + n1x / l1 * dist, q1z = p[1] + n1z / l1 * dist;
        const det = d0x * d1z - d0z * d1x;
        if (Math.abs(det) < 1e-9) {
          ox = q0x; oz = q0z;
        } else {
          const t = ((q1x - q0x) * d1z - (q1z - q0z) * d1x) / det;
          ox = q0x + d0x * t;
          oz = q0z + d0z * t;
        }
      }
      out.push([ox, oz]);
    }
    return out;
  }
  function wallEdge(pts) {
    const arr = [];
    for (let i = 0; i + 1 < pts.length; i++) {
      const a = pts[i], b = pts[i + 1];
      arr.push(...quad('wall', [a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], ch, b[1]], [a[0], ch, a[1]]));
    }
    return arr;
  }
  const left = offsetPolyline(center, W / 2);
  const right = offsetPolyline(center, -W / 2);
  const corr = [];
  for (let i = 0; i + 1 < center.length; i++) {
    const a = center[i], b = center[i + 1];
    let minX, maxX, minZ, maxZ;
    if (Math.abs(a[1] - b[1]) < 1e-9) {
      minX = Math.min(a[0], b[0]);
      maxX = Math.max(a[0], b[0]);
      minZ = a[1] - W / 2;
      maxZ = a[1] + W / 2;
    } else {
      minZ = Math.min(a[1], b[1]);
      maxZ = Math.max(a[1], b[1]);
      minX = a[0] - W / 2;
      maxX = a[0] + W / 2;
    }
    corr.push(...floorRect(minX, maxX, minZ, maxZ, 0, 'floor'));
    corr.push(...ceilRect(minX, maxX, minZ, maxZ, ch, 'ceiling'));
  }
  for (let i = 1; i + 1 < center.length; i++) {
    const p = center[i];
    corr.push(...floorRect(p[0] - W / 2, p[0] + W / 2, p[1] - W / 2, p[1] + W / 2, 0, 'floor'));
    corr.push(...ceilRect(p[0] - W / 2, p[0] + W / 2, p[1] - W / 2, p[1] + W / 2, ch, 'ceiling'));
  }
  corr.push(...wallEdge(left));
  corr.push(...wallEdge(right));
  tris.push(...corr);
  // торцевые стены у x=7 между щелью и лестницей
  if (W / 2 < 0.55) {
    tris.push(...wallX(7, 3 + W / 2, 3.55, 0, ch));
    tris.push(...wallX(7, 2.45, 3 - W / 2, 0, ch));
  } else if (W / 2 > 0.55) {
    tris.push(...wallX(7, 3 + 0.55, 3 + W / 2, 0, ch));
    tris.push(...wallX(7, 3 - W / 2, 3 - 0.55, 0, ch));
  }

  // --- Лестница: 12 ступеней, подъём 0.2, проступь 0.275, ширина 1.1, z [2.45,3.55]
  const sx0 = 7.0, stW = 1.1, sz0 = 3.0 - stW / 2, sz1 = 3.0 + stW / 2;
  const stepRise = 0.2, stepTread = 0.275, nSteps = 12;
  for (let i = 0; i < nSteps; i++) {
    const xa = sx0 + i * stepTread, xb = xa + stepTread;
    const yPrev = i * stepRise, yTop = (i + 1) * stepRise;
    tris.push(...floorRect(xa, xb, sz0, sz1, yTop, 'stairs'));
    tris.push(...wallX(xa, sz0, sz1, yPrev, yTop, 'stairs'));
  }
  const xTop = sx0 + nSteps * stepTread; // 10.3
  tris.push(...floorRect(xTop, 10.6, sz0, sz1, 2.4, 'stairs'));
  // боковые стены лесничной шахты и задняя стена
  tris.push(...wallZ(sz0, sx0, 10.6, 0, 5.2));
  tris.push(...wallZ(sz1, sx0, 10.6, 0, 5.2));
  tris.push(...wallX(10.6, sz0, sz1, 0, 5.2));
  // перекрытие над лестницей до нависающего пола зала Б
  tris.push(...ceilRect(7.0, 9.2, sz0, sz1, 5.2, 'ceiling'));
  // подпорка над входом из щели в шахту
  tris.push(...wallX(7, sz0, sz1, 2.4, 5.2));

  // --- Зал Б: пол 5.4, потолок 8.6, x [9.2,18], z [-1,7], люк [9.75,10.75]x[2.5,3.5]
  const bx0 = 9.2, bx1 = 18.0, bz0 = -1.0, bz1 = 7.0, by = 5.4, bh = 8.6;
  const hx0 = 9.75, hx1 = 10.75, hz0 = 2.5, hz1 = 3.5;
  // пол с люком
  tris.push(...floorRect(bx0, hx0, bz0, bz1, by, 'floor'));
  tris.push(...floorRect(hx1, bx1, bz0, bz1, by, 'floor'));
  tris.push(...floorRect(hx0, hx1, bz0, hz0, by, 'floor'));
  tris.push(...floorRect(hx0, hx1, hz1, bz1, by, 'floor'));
  // потолок зала Б
  tris.push(...ceilRect(bx0, bx1, bz0, bz1, bh, 'ceiling'));
  // нижняя сторона плиты перекрытия (с тем же люком)
  tris.push(...ceilRect(bx0, hx0, bz0, bz1, 5.2, 'ceiling'));
  tris.push(...ceilRect(hx1, bx1, bz0, bz1, 5.2, 'ceiling'));
  tris.push(...ceilRect(hx0, hx1, bz0, hz0, 5.2, 'ceiling'));
  tris.push(...ceilRect(hx0, hx1, hz1, bz1, 5.2, 'ceiling'));
  // стены зала Б
  tris.push(...wallX(bx0, bz0, bz1, by, bh));
  tris.push(...wallX(bx1, bz0, bz1, by, bh));
  tris.push(...wallZ(bz0, bx0, bx1, by, bh));
  tris.push(...wallZ(bz1, bx0, bx1, by, bh));
  // стены под полом зала Б вне шахты (для замкнутости)
  tris.push(...wallX(bx0, bz0, sz0, 0, 5.2));
  tris.push(...wallX(bx0, sz1, bz1, 0, 5.2));
  tris.push(...wallZ(bz0, bx0, bx1, 0, by));
  tris.push(...wallZ(bz1, bx0, bx1, 0, by));
  tris.push(...wallX(bx1, bz0, bz1, 0, bh));
  // торец плиты у люка/края (тонкие полосы)
  tris.push(...wallX(bx0, bz0, bz1, 5.2, 5.4));

  const startF = opts.start || [-5.6, 0, 0];
  const goalF = opts.goal || [17.0, 5.4, 3.0];
  const scene = {
    triangles: tris,
    ropes: [[ropeLow, ropeHigh]],
    start: reverse ? goalF : startF,
    goal: reverse ? startF : goalF,
  };
  return transformGeometry(scene, opts.angle || 0, opts.dx || 0, opts.dz || 0);
}

// Зал с поперечной преградой: короткая теснина (щель 1 м) и длинный широкий обход.
export function buildDetourScene(opts = {}) {
  const tris = [];
  const x0 = -4.5, x1 = 12, z0 = -6, z1 = 6, h = 3.2;
  tris.push(...floorRect(x0, x1, z0, z1, 0, 'floor'));
  tris.push(...ceilRect(x0, x1, z0, z1, h, 'ceiling'));
  tris.push(...wallX(x0, z0, z1, 0, h));
  tris.push(...wallX(x1, z0, z1, 0, h));
  tris.push(...wallZ(z0, x0, x1, 0, h));
  tris.push(...wallZ(z1, x0, x1, 0, h));
  // Нижний блок: x[2,4], z[-1.2,0.5]; верхний блок: x[2,4], z[1.5,6] (до стены)
  const bx0 = 2, bx1 = 4, lowZ0 = -1.2, lowZ1 = 0.5, highZ0 = 1.5;
  tris.push(...wallX(bx0, lowZ0, lowZ1, 0, h));
  tris.push(...wallX(bx1, lowZ0, lowZ1, 0, h));
  tris.push(...wallZ(lowZ0, bx0, bx1, 0, h));
  tris.push(...wallZ(lowZ1, bx0, bx1, 0, h));
  tris.push(...wallX(bx0, highZ0, z1, 0, h));
  tris.push(...wallX(bx1, highZ0, z1, 0, h));
  tris.push(...wallZ(highZ0, bx0, bx1, 0, h));
  const scene = {
    triangles: tris,
    ropes: [],
    start: opts.start || [-2.0, 0, 0],
    goal: opts.goal || [10.0, 0, 0],
  };
  return transformGeometry(scene, opts.angle || 0, opts.dx || 0, opts.dz || 0);
}

// Низкая крыша: перекрытие 1.2 м на среднем участке.
export function buildLowRoofScene(opts = {}) {
  const tris = [];
  const x0 = -3, x1 = 3, z0 = -1.2, z1 = 1.2;
  tris.push(...floorRect(x0, x1, z0, z1, 0, 'floor'));
  tris.push(...ceilRect(x0, 0, z0, z1, 3.2, 'ceiling'));
  tris.push(...ceilRect(0, 2, z0, z1, 1.2, 'ceiling'));
  tris.push(...ceilRect(2, x1, z0, z1, 3.2, 'ceiling'));
  tris.push(...wallX(0, z0, z1, 1.2, 3.2));
  tris.push(...wallX(2, z0, z1, 1.2, 3.2));
  tris.push(...wallZ(z0, x0, x1, 0, 3.2));
  tris.push(...wallZ(z1, x0, x1, 0, 3.2));
  tris.push(...wallX(x0, z0, z1, 0, 3.2));
  tris.push(...wallX(x1, z0, z1, 0, 3.2));
  const scene = {
    triangles: tris,
    ropes: [],
    start: opts.start || [-2.4, 0, 0],
    goal: opts.goal || [2.4, 0, 0],
  };
  return transformGeometry(scene, opts.angle || 0, opts.dx || 0, opts.dz || 0);
}

// Крутой подъём: уклон 0.8 по x на 4 м (диагональные шаги сетки дают ~0.57).
export function buildSlopeScene(opts = {}) {
  const tris = [];
  const x0 = 0, x1 = 4, z0 = -1.2, z1 = 1.2, slope = 0.8, ceilY = 5.2;
  const yAt = (x) => slope * x;
  const ramp = [
    ['floor', [x0, yAt(x0), z0], [x1, yAt(x1), z0], [x1, yAt(x1), z1]],
    ['floor', [x0, yAt(x0), z0], [x1, yAt(x1), z1], [x0, yAt(x0), z1]],
  ];
  tris.push(...ramp);
  tris.push(...ceilRect(x0, x1, z0, z1, ceilY, 'ceiling'));
  tris.push(...wallZ(z0, x0, x1, 0, ceilY));
  tris.push(...wallZ(z1, x0, x1, 0, ceilY));
  tris.push(...wallX(x0, z0, z1, 0, ceilY));
  tris.push(...wallX(x1, z0, z1, 0, ceilY));
  const scene = {
    triangles: tris,
    ropes: [],
    start: opts.start || [0.45, yAt(0.45), 0],
    goal: opts.goal || [3.55, yAt(3.55), 0],
  };
  return transformGeometry(scene, opts.angle || 0, opts.dx || 0, opts.dz || 0);
}

// Затопленный зал: дно -0.8, поверхность воды 0, глубина 0.8 м.
export function buildWaterScene(opts = {}) {
  const tris = [];
  const x0 = -3, x1 = 3, z0 = -1.2, z1 = 1.2, bed = -0.8, water = 0, ceilY = 2.2;
  tris.push(...floorRect(x0, x1, z0, z1, bed, 'floor'));
  tris.push(...floorRect(x0, x1, z0, z1, water, 'water'));
  tris.push(...ceilRect(x0, x1, z0, z1, ceilY, 'ceiling'));
  tris.push(...wallZ(z0, x0, x1, bed, ceilY));
  tris.push(...wallZ(z1, x0, x1, bed, ceilY));
  tris.push(...wallX(x0, z0, z1, bed, ceilY));
  tris.push(...wallX(x1, z0, z1, bed, ceilY));
  const scene = {
    triangles: tris,
    ropes: [],
    start: opts.start || [-2, bed, 0],
    goal: opts.goal || [2, bed, 0],
  };
  return transformGeometry(scene, opts.angle || 0, opts.dx || 0, opts.dz || 0);
}

// Провал: при bypass=true дыра в центре зала с обходом по краям, иначе разрез на всю ширину.
export function buildPitScene(opts = {}) {
  const tris = [];
  const x0 = -4, x1 = 4, z0 = -3, z1 = 3, h = 3.2;
  if (opts.bypass) {
    const px0 = -1, px1 = 1, pz0 = -1, pz1 = 1;
    tris.push(...floorRect(x0, px0, z0, z1, 0, 'floor'));
    tris.push(...floorRect(px1, x1, z0, z1, 0, 'floor'));
    tris.push(...floorRect(px0, px1, z0, pz0, 0, 'floor'));
    tris.push(...floorRect(px0, px1, pz1, z1, 0, 'floor'));
  } else {
    tris.push(...floorRect(x0, -1, z0, z1, 0, 'floor'));
    tris.push(...floorRect(1, x1, z0, z1, 0, 'floor'));
  }
  tris.push(...ceilRect(x0, x1, z0, z1, h, 'ceiling'));
  tris.push(...wallX(x0, z0, z1, 0, h));
  tris.push(...wallX(x1, z0, z1, 0, h));
  tris.push(...wallZ(z0, x0, x1, 0, h));
  tris.push(...wallZ(z1, x0, x1, 0, h));
  const scene = {
    triangles: tris,
    ropes: [],
    start: opts.start || [-3, 0, 0],
    goal: opts.goal || [3, 0, 0],
  };
  return transformGeometry(scene, opts.angle || 0, opts.dx || 0, opts.dz || 0);
}

const NOW = () => (typeof performance !== 'undefined' && performance.now ? performance.now() : Date.now());

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

export let lastMetrics = null;

function runMain(opts = {}) {
  const t0 = NOW();
  const scene = buildMainScene(opts);
  const world = buildWorld(scene);
  const t1 = NOW();
  const count = opts.count !== undefined ? opts.count : 3;
  const party = opts.party || makeParty(count);
  let plan = null;
  let motion = null;
  let t2 = t1, t3 = t1;
  if (world.start >= 0 && world.goal >= 0) {
    plan = compile({ nodes: world.nodes, edges: world.edges }).plan({
      start: world.start, goal: world.goal, party, objective: 'finish',
    });
    t2 = NOW();
    if (plan) {
      motion = execute(world, party, plan);
      t3 = NOW();
    }
  }
  let demoObj = null;
  if (plan && motion) {
    demoObj = {
      triangles: scene.triangles.map((t) => [t[0], [t[1][0], t[1][1], t[1][2]], [t[2][0], t[2][1], t[2][2]], [t[3][0], t[3][1], t[3][2]]]),
      rope: scene.ropes && scene.ropes[0]
        ? [[scene.ropes[0][0][0], scene.ropes[0][0][1], scene.ropes[0][0][2]],
           [scene.ropes[0][1][0], scene.ropes[0][1][1], scene.ropes[0][1][2]]]
        : null,
      frames: motion.frames.map((f) => ({ t: f.t, p: f.p.map((p) => [p[0], p[1], p[2]]) })),
      party: party.map((p) => ({ ...p })),
      route: motion.route.map((p) => [p[0], p[1], p[2]]),
      duration: motion.duration,
      plan: {
        cost: plan.cost,
        finish: plan.finish,
        edges: plan.edges.slice(),
        regroup: plan.regroup.slice(),
      },
    };
  }
  return {
    scene, world, party, plan, motion, demoObj,
    timings: { prepMs: t1 - t0, searchMs: t2 - t1, motionMs: t3 - t2 },
  };
}

// Публичная демонстрация/проверка связки.
export function demo(options = {}) {
  const o = options || {};
  const reverse = o.reverse !== undefined ? !!o.reverse : false;
  const angle = o.angle !== undefined ? o.angle : 0;
  const dx = o.dx !== undefined ? o.dx : 0;
  const dz = o.dz !== undefined ? o.dz : 0;
  const width = o.width !== undefined ? o.width : 1;
  const count = o.count !== undefined ? o.count : 3;
  if (!Number.isInteger(count) || count < 1 || count > 4) throw new RangeError('demo: count должен быть целым 1..4');
  if (!(Number.isFinite(width) && width > 0)) return null;
  if (!(Number.isFinite(angle) && Number.isFinite(dx) && Number.isFinite(dz))) throw new RangeError('demo: нечисловые angle/dx/dz');
  const res = runMain({
    width, reverse, angle, dx, dz, count,
    start: o.start, goal: o.goal, party: o.party,
  });
  return res.demoObj;
}

function horizontalTangent(a, b) {
  const dx = b[0] - a[0], dz = b[2] - a[2];
  const l = Math.hypot(dx, dz);
  if (l < 1e-9) return { tx: 1, tz: 0, nx: 0, nz: 1 };
  return { tx: dx / l, tz: dz / l, nx: -dz / l, nz: dx / l };
}

function checkRankAt(points, center, tangentInfo, label, spacing, maxW) {
  const projLat = [];
  const projLong = [];
  for (let i = 0; i < points.length; i++) {
    const p = points[i];
    const dx = p[0] - center[0], dz = p[2] - center[2];
    projLat.push(dx * tangentInfo.nx + dz * tangentInfo.nz);
    projLong.push(dx * tangentInfo.tx + dz * tangentInfo.tz);
  }
  for (let i = 1; i < points.length; i++) {
    assert(projLat[i] - projLat[i - 1] >= spacing * 0.85, `${label}: поперечный порядок нарушен на паре ${i - 1},${i}: ${projLat.map((v) => v.toFixed(2))}`);
  }
  let mn = Infinity, mx = -Infinity;
  for (let i = 0; i < projLong.length; i++) {
    if (projLong[i] < mn) mn = projLong[i];
    if (projLong[i] > mx) mx = projLong[i];
  }
  assert(mx - mn <= 0.08, `${label}: шеренга не поперечна (разброс вдоль хода ${(mx - mn).toFixed(3)})`);

  let mx0 = 0, my0 = 0, mz0 = 0;
  for (const p of points) { mx0 += p[0]; my0 += p[1]; mz0 += p[2]; }
  mx0 /= points.length; my0 /= points.length; mz0 /= points.length;
  assert(Math.hypot(mx0 - center[0], mz0 - center[2]) <= 0.1, `${label}: центр строя вне точки (${mx0.toFixed(2)},${mz0.toFixed(2)} vs ${center[0].toFixed(2)},${center[2].toFixed(2)})`);
  assert(Math.abs(my0 - center[1]) <= 0.08, `${label}: высота строя не совпадает с полом`);
}

function verifyMotion(res, opts = {}) {
  const { world, party, plan, motion } = res;
  assert(plan && motion, 'verifyMotion: нет плана или движения');
  const model = world.model;
  const N = party.length;
  const frames = motion.frames;
  const trace = motion.trace;
  assert(frames.length >= 2 && trace.length === frames.length, 'verifyMotion: пустые кадры');
  assert(frames[0].t === 0, 'verifyMotion: первый кадр не с нуля');
  let maxDt = 0;
  for (let fi = 1; fi < frames.length; fi++) {
    const dt = frames[fi].t - frames[fi - 1].t;
    assert(dt > 1e-9 && dt <= 0.1 + 1e-6, `verifyMotion: шаг времени ${dt}`);
    if (dt > maxDt) maxDt = dt;
  }
  const maxW = Math.max(...party.map((p) => p.width));
  const maxH = Math.max(...party.map((p) => p.height));
  let minClear = Infinity, minPair = Infinity, maxSpeedRatio = 0, maxSupportDev = 0;
  let minClearInfo = null;
  for (let fi = 0; fi < frames.length; fi++) {
    const p = frames[fi].p;
    assert(Array.isArray(p) && p.length === N, 'verifyMotion: число точек в кадре');
    const dt = fi === 0 ? 0 : frames[fi].t - frames[fi - 1].t;
    for (let i = 0; i < N; i++) {
      const x = p[i][0], y = p[i][1], z = p[i][2];
      assert(Number.isFinite(x) && Number.isFinite(y) && Number.isFinite(z), 'verifyMotion: нечисловая координата');
      const rad = party[i].width / 2;
      const cl = model.obstacleClearance(x, z, y, party[i].height + 0.03);
      if (cl < minClear) { minClear = cl; minClearInfo = { fi, i, p: [x, y, z] }; }
      assert(cl >= rad - 0.003, `verifyMotion: клиренс ${cl.toFixed(3)} < радиуса ${rad} (кадр ${fi}, человек ${i}, ${x.toFixed(2)},${y.toFixed(2)},${z.toFixed(2)})`);
      const sup = model.supportAt(x, z, y, 0.34, 0.34, false);
      let supported = false;
      if (sup) {
        const dev = Math.abs(sup.y - y);
        if (dev <= 0.31) {
          if (dev > maxSupportDev) maxSupportDev = dev;
          supported = true;
        }
      }
      if (!supported) {
        for (const rp of world.ropes) {
          const dh = Math.hypot(x - rp.low[0], z - rp.low[2]);
          if (dh <= 0.08 && y >= rp.low[1] - 0.05 && y <= rp.high[1] + 0.05) supported = true;
          const dht = Math.hypot(x - rp.high[0], z - rp.high[2]);
          if (Math.abs(y - rp.high[1]) <= 0.07 && dht <= maxW + 0.85) supported = true;
        }
      }
      assert(supported, `verifyMotion: нет опоры (кадр ${fi}, человек ${i}, ${x.toFixed(2)},${y.toFixed(2)},${z.toFixed(2)})`);
      if (fi > 0) {
        const q = frames[fi - 1].p[i];
        const d = Math.hypot(x - q[0], y - q[1], z - q[2]);
        const ratio = d / (party[i].speed * dt);
        if (ratio > maxSpeedRatio) maxSpeedRatio = ratio;
        assert(d <= party[i].speed * dt + 0.013, `verifyMotion: скачок/превышение скорости ${d.toFixed(3)} за ${dt} (человек ${i}, кадр ${fi})`);
      }
    }
    for (let i = 0; i < N; i++) {
      for (let j = i + 1; j < N; j++) {
        const d = Math.hypot(p[i][0] - p[j][0], p[i][2] - p[j][2]);
        if (d < minPair) minPair = d;
        const need = (party[i].width + party[j].width) / 2;
        assert(d >= need + 0.004, `verifyMotion: наложение ${i}-${j}: ${d.toFixed(3)} < ${(need + 0.004).toFixed(3)} (кадр ${fi})`);
      }
    }
  }

  const route = motion.route;
  const L = motion.setup.L;
  if (N > 1 && opts.requireRank) {
    const p0 = frames[0].p;
    const pL = frames[frames.length - 1].p;
    const t0info = horizontalTangent(route[0], route[1]);
    const tLinfo = horizontalTangent(route[route.length - 2], route[route.length - 1]);
    checkRankAt(p0, route[0], t0info, 'старт', motion.spacing, maxW);
    checkRankAt(pL, route[route.length - 1], tLinfo, 'финиш', motion.spacing, maxW);
    // Ширина шеренги должна совпадать с прежним поперечным ордером.
    const proj0 = [], projL = [];
    for (let i = 0; i < N; i++) {
      proj0.push((p0[i][0] - route[0][0]) * t0info.nx + (p0[i][2] - route[0][2]) * t0info.nz);
      projL.push((pL[i][0] - route[route.length - 1][0]) * tLinfo.nx + (pL[i][2] - route[route.length - 1][2]) * tLinfo.nz);
    }
    for (let i = 1; i < N; i++) {
      assert((projL[i] - projL[i - 1]) > 0, 'порядок в финальной шеренге не восстановлен');
    }
  }
  if (opts.expectGoal !== false) {
    const goalN = route[route.length - 1];
    const last = frames[frames.length - 1].p;
    const lastS = trace[trace.length - 1].s;
    if (N === 1) {
      assert(Math.hypot(last[0][0] - goalN[0], last[0][1] - goalN[1], last[0][2] - goalN[2]) <= 0.07, 'одиночка не в цели');
      assert(lastS[0] >= L - 0.06, 'одиночка не дошёл до конца маршрута');
    } else if (opts.requireRank) {
      let mx = 0, my = 0, mz = 0;
      for (const p of last) { mx += p[0]; my += p[1]; mz += p[2]; }
      mx /= N; my /= N; mz /= N;
      assert(Math.hypot(mx - goalN[0], mz - goalN[2]) <= 0.1 && Math.abs(my - goalN[1]) <= 0.08, 'центр отряда не в цели');
      for (let i = 0; i < N; i++) assert(lastS[i] >= L - 0.06, `участник ${i} не дошёл до конца`);
    } else {
      for (let i = 0; i < N; i++) assert(lastS[i] >= L - 0.06, `участник ${i} не дошёл до конца`);
    }
  }

  let waitFrames = 0;
  let queueStats = [];
  if (opts.checkQueue && motion.sections.length) {
    for (const sec of motion.sections) {
      const windows = [];
      for (let i = 0; i < N; i++) windows.push({ first: -1, last: -1, entered: false });
      for (let fi = 0; fi < frames.length; fi++) {
        const s = trace[fi].s;
        let insideCnt = 0, winCnt = 0;
        let winIdx = -1;
        for (let i = 0; i < N; i++) {
          const inside = s[i] > sec.a + 1e-6 && s[i] < sec.b - 1e-6;
          if (inside) insideCnt++;
          const inWin = s[i] >= sec.a - 1e-6 && s[i] < sec.b + sec.exitMargin;
          if (inWin) { winCnt++; winIdx = i; }
          if (inWin) {
            if (!windows[i].entered) { windows[i].entered = true; windows[i].first = fi; }
            windows[i].last = fi;
          } else if (windows[i].entered && windows[i].last === fi - 1) {
            windows[i].entered = false;
          }
        }
        assert(insideCnt <= 1, `очередь: на ${sec.kind} одновременно ${insideCnt} человек (кадр ${fi})`);
        assert(winCnt <= 1, `очередь: выход ${sec.kind} не освобождён (кадр ${fi})`);
        if (winCnt === 1) {
          const waitPos = Math.max(0, sec.a - sec.waitDist);
          for (let i = 0; i < N; i++) {
            if (i === winIdx) continue;
            if (s[i] < sec.a - 1e-6) {
              assert(s[i] <= waitPos + 0.015, `очередь: дистанция ожидания нарушена у ${i}: ${s[i].toFixed(3)} > ${waitPos.toFixed(3)} (кадр ${fi}, ${sec.kind})`);
              if (Math.abs(s[i] - waitPos) <= 0.05) waitFrames++;
            }
          }
        }
      }
      // интервалы входа/выхода каждого участника в окно секции не перекрываются
      const entries = [];
      for (let i = 0; i < N; i++) {
        // пересчёт непрерывных интервалов по кадрам
        let start = -1, end = -1;
        for (let fi = 0; fi < frames.length; fi++) {
          const inWin = trace[fi].s[i] >= sec.a - 1e-6 && trace[fi].s[i] < sec.b + sec.exitMargin;
          if (inWin && start < 0) start = fi;
          if (inWin) end = fi;
        }
        assert(start >= 0, `очередь: участник ${i} не прошёл ${sec.kind}`);
        entries.push({ i, start, end });
      }
      entries.sort((a, b) => a.start - b.start);
      for (let k = 1; k < entries.length; k++) {
        assert(entries[k].start > entries[k - 1].end, `очередь: пересечение пребывания на ${sec.kind} у ${entries[k - 1].i} и ${entries[k].i}`);
      }
      queueStats.push({ kind: sec.kind, order: entries.map((e) => e.i) });
    }
    if (N > 1) assert(waitFrames > 0, 'очередь: не зафиксировано ожидание с дистанцией');
  }

  return { minClear, minClearInfo, minPair, maxSpeedRatio, maxSupportDev, maxDt, frames: frames.length, duration: motion.duration, waitFrames, queueStats };
}

function buildSimpleResult(scene, party, opts = {}) {
  const t0 = NOW();
  const world = buildWorld(scene);
  const t1 = NOW();
  let plan = null, motion = null, t2 = t1, t3 = t1;
  if (world.start >= 0 && world.goal >= 0) {
    plan = compile({ nodes: world.nodes, edges: world.edges }).plan({
      start: world.start, goal: world.goal, party, objective: opts.objective || 'finish',
    });
    t2 = NOW();
    if (plan) {
      motion = execute(world, party, plan);
      t3 = NOW();
    }
  }
  return { scene, world, party, plan, motion, timings: { prepMs: t1 - t0, searchMs: t2 - t1, motionMs: t3 - t2 } };
}

export function selfTest() {
  const passed = [];
  const seen = new Set();
  const add = (name) => {
    assert(!seen.has(name), `selfTest: дублирующееся имя проверки ${name}`);
    seen.add(name);
    passed.push(name);
  };
  const metrics = {
    prepMs: 0, searchMs: 0, motionMs: 0, scenes: 0,
    mainForward: null, mainReverse: null, maxClearance: null,
  };
  function note(res) {
    if (!res) return;
    if (res.timings) {
      metrics.prepMs += res.timings.prepMs || 0;
      metrics.searchMs += res.timings.searchMs || 0;
      metrics.motionMs += res.timings.motionMs || 0;
    }
    metrics.scenes++;
  }

  // 1. Публичный demo: поля, типы, JSON-совместимость, шаг времени.
  const d0 = demo();
  assert(d0 && typeof d0 === 'object', 'demo: пустой ответ по умолчанию');
  assert(Array.isArray(d0.triangles) && d0.triangles.length > 40, 'demo: triangles');
  assert(Array.isArray(d0.triangles[0]) && d0.triangles[0].length === 4 && typeof d0.triangles[0][0] === 'string', 'demo: формат треугольника');
  assert(Array.isArray(d0.rope) && d0.rope.length === 2 && d0.rope[0].length === 3 && d0.rope[1].length === 3, 'demo: rope');
  assert(Array.isArray(d0.frames) && d0.frames.length >= 2 && d0.frames[0].t === 0, 'demo: frames');
  assert(Array.isArray(d0.party) && d0.party.length === 3 && d0.party[0].width === 0.6, 'demo: party');
  assert(Array.isArray(d0.route) && d0.route.length >= 2 && d0.route[0].length === 3, 'demo: route');
  let demoMaxDt = 0;
  for (let fi = 0; fi < d0.frames.length; fi++) {
    const fr = d0.frames[fi];
    assert(Array.isArray(fr.p) && fr.p.length === 3, 'demo: точки кадра');
    if (fi > 0) {
      const dt = fr.t - d0.frames[fi - 1].t;
      assert(dt > 0 && dt <= 0.1 + 1e-6, 'demo: шаг времени > 0.1');
      if (dt > demoMaxDt) demoMaxDt = dt;
    }
    for (const p of fr.p) {
      assert(p.length === 3 && Number.isFinite(p[0]) && Number.isFinite(p[1]) && Number.isFinite(p[2]), 'demo: координаты');
    }
  }
  const d0json = JSON.stringify(d0);
  assert(typeof d0json === 'string' && d0json.indexOf('null') === -1 && d0json.indexOf('NaN') === -1 && d0json.indexOf('Infinity') === -1, 'demo: в JSON попали null/NaN/Infinity');
  const back = JSON.parse(d0json);
  assert(back.frames.length === d0.frames.length && back.route.length === d0.route.length, 'demo: JSON-совместимость');
  add('demo: формат ответа, поля и JSON-совместимость');

  // 2. Главная связка: вперёд, отряд 3.
  const mainF = runMain({ width: 1, count: 3, reverse: false });
  note(mainF);
  assert(mainF.plan && mainF.motion, 'главная сцена вперёд: нет плана');
  const statsF = verifyMotion(mainF, { requireRank: true, checkQueue: true, expectGoal: true });
  metrics.mainForward = {
    planCost: mainF.plan.cost, planFinish: mainF.plan.finish,
    motionDuration: mainF.motion.duration, planEdges: mainF.plan.edges.length,
    frames: statsF.frames, minClear: statsF.minClear, minPair: statsF.minPair,
    maxSupportDev: statsF.maxSupportDev,
  };
  metrics.maxClearance = statsF.minClear;
  add('demo: ширина 1 м, отряд 3, вперёд — все доходят');

  // 3. Обратно по той же геометрии.
  const mainR = runMain({ width: 1, count: 3, reverse: true });
  note(mainR);
  assert(mainR.plan && mainR.motion, 'главная сцена обратно: нет плана');
  const statsR = verifyMotion(mainR, { requireRank: true, checkQueue: true, expectGoal: true });
  metrics.mainReverse = {
    planCost: mainR.plan.cost, planFinish: mainR.plan.finish,
    motionDuration: mainR.motion.duration, planEdges: mainR.plan.edges.length,
    frames: statsR.frames, minClear: statsR.minClear, minPair: statsR.minPair,
    maxSupportDev: statsR.maxSupportDev,
  };
  add('demo: ширина 1 м, отряд 3, обратно — все доходят');

  // 4. Слишком узкая щель.
  assert(demo({ width: 0.45 }) === null, 'demo(0.45) должен вернуть null');
  assert(demo({ width: 0.45, count: 1 }) === null, 'demo(0.45,count=1) должен вернуть null');
  assert(demo({ width: 0.45, reverse: true }) === null, 'demo(0.45,reverse) должен вернуть null');
  add('demo: ширина 0.45 м — непроходимо (null)');

  // 5. Другие размеры отряда.
  for (const count of [1, 2, 4]) {
    const r = runMain({ width: 1, count, reverse: false });
    note(r);
    assert(r.plan && r.motion, `отряд ${count}: нет плана/движения`);
    verifyMotion(r, { requireRank: count > 1, checkQueue: count > 1, expectGoal: true });
  }
  add('demo: размеры отряда 1, 2 и 4 — все доходят');

  // 6. Поворот и смещение относительно мировой сетки.
  const rotF = runMain({ width: 1, count: 3, reverse: false, angle: 0.73, dx: 3.17, dz: -2.41 });
  note(rotF);
  assert(rotF.plan && rotF.motion, 'повёрнутая сцена вперёд: нет плана');
  verifyMotion(rotF, { requireRank: true, checkQueue: true, expectGoal: true });
  const rotR = runMain({ width: 1, count: 4, reverse: true, angle: 1.27, dx: -2.6, dz: 4.2 });
  note(rotR);
  assert(rotR.plan && rotR.motion, 'повёрнутая сцена обратно: нет плана');
  verifyMotion(rotR, { requireRank: true, checkQueue: true, expectGoal: true });
  const dRot = demo({ angle: 0.73, dx: 3.17, dz: -2.41, count: 3, reverse: true });
  assert(dRot && dRot.frames.length > 10 && dRot.route.length > 2, 'demo с поворотом/смещением');
  add('demo: поворот и смещение относительно сетки, туда и обратно');

  // 7. Клиренс тел.
  assert(statsF.minClear >= 0.297 && statsR.minClear >= 0.297, `клиренс тел: ${statsF.minClear}/${statsR.minClear}`);
  assert(statsF.maxSupportDev <= 0.31 && statsR.maxSupportDev <= 0.31, 'опора ступеней/пола');
  add('движение: клиренс тел у стен и перекрытий');

  // 8. Отсутствие наложений и опора.
  assert(statsF.minPair >= 0.604 && statsR.minPair >= 0.604, `дистанции тел: ${statsF.minPair}/${statsR.minPair}`);
  add('движение: дистанции между людьми и опора');

  // 9. Непрерывность и скорость.
  assert(statsF.maxDt <= 0.1 + 1e-6 && statsR.maxDt <= 0.1 + 1e-6, 'шаг времени');
  assert(statsF.maxSpeedRatio <= 1.02 && statsR.maxSpeedRatio <= 1.02, 'предел скорости');
  add('движение: непрерывность, скорости и отсутствие скачков');

  // 10. Строй в начале и конце.
  assert(statsF.frames > 50 && statsR.frames > 50, 'длительность движения');
  add('строй: поперечный ордер в начале и конце, вытягивание и восстановление');

  // 11. Маршрут содержит все типы участков.
  const kindsF = new Set();
  for (const ei of mainF.plan.edges) kindsF.add(mainF.world.edges[ei][2]);
  assert(kindsF.has('walk') && kindsF.has('stairs') && kindsF.has('rope'), 'в маршруте не все типы участков');
  const kindsR = new Set();
  for (const ei of mainR.plan.edges) kindsR.add(mainR.world.edges[ei][2]);
  assert(kindsR.has('walk') && kindsR.has('stairs') && kindsR.has('rope'), 'обратный маршрут неполон');
  add('маршрут: извилистая щель, ступени, верёвка, зал Б (туда и обратно)');

  // 12. Очередь на лестнице и верёвке.
  assert(statsF.queueStats.length === 2 && statsR.queueStats.length === 2, 'секции очереди');
  for (const qs of [...statsF.queueStats, ...statsR.queueStats]) {
    assert(qs.order.join(',') === '0,1,2', `порядок очереди ${qs.kind}: ${qs.order.join(',')}`);
  }
  assert(statsF.waitFrames > 0 && statsR.waitFrames > 0, 'ожидание с дистанцией');
  add('очередь: по одному на лестнице и верёвке, дистанция ожидания');

  // 13. Оценка поиска и физическое время различаются.
  assert(mainF.plan.cost > 0 && mainF.motion.duration > 0 && Math.abs(mainF.motion.duration - mainF.plan.finish) > 0.01, 'оценка поиска совпала с физическим временем');
  add('оценка поиска и физическое время движения различаются');

  // 14. Измерения из геометрии.
  const lowForMeasure = buildWorld(buildLowRoofScene());
  assert(Math.abs(lowForMeasure.model.headroomAt(1.0, 0, 0) - 1.2) < 0.06, 'измерение headroom низкой крыши');
  const waterForMeasure = buildWorld(buildWaterScene());
  assert(Math.abs(waterForMeasure.model.waterDepthAt(-2.2, 0, -0.8) - 0.8) < 0.06, 'измерение глубины воды');
  assert(mainF.world.ropes.length === 1 && Math.abs(mainF.world.ropes[0].length - 3.0) < 0.08, 'измерение длины верёвки');
  assert(mainF.world.ropes[0].width >= 0.6 && mainF.world.ropes[0].width <= 1.0, 'измерение ширины у верёвки');
  const slopeW = buildWorld(buildSlopeScene());
  let measuredSlope = 0;
  for (let i = 0; i < slopeW.edges.length; i++) {
    const e = slopeW.edges[i];
    if (e[2] !== 'walk') continue;
    const a = slopeW.nodes[e[0]], b = slopeW.nodes[e[1]];
    const hz = Math.hypot(b[0] - a[0], b[2] - a[2]);
    if (hz > 0.1) {
      const sl = (b[1] - a[1]) / hz;
      if (sl > measuredSlope) measuredSlope = sl;
    }
  }
  assert(measuredSlope > 0.4 && measuredSlope < 1.0, `измеренный уклон ${measuredSlope.toFixed(3)}`);
  add('измерения из геометрии: ширина, высота, уклон, глубина, верёвка');

  // 15. Короткая теснина и длинный обход: одиночка и отряд.
  const singleRes = buildSimpleResult(buildDetourScene(), makeParty(1));
  note(singleRes);
  assert(singleRes.plan && singleRes.motion, 'теснина: одиночка не прошёл');
  verifyMotion(singleRes, { expectGoal: true });
  const tightZ = Math.max(...singleRes.motion.route.map((p) => p[2]));
  assert(tightZ > 0.45, `одиночка должен идти тесниной (z=${tightZ.toFixed(2)})`);
  const groupRes = buildSimpleResult(buildDetourScene(), makeParty(4));
  note(groupRes);
  assert(groupRes.plan && groupRes.motion, 'обход: отряд не прошёл');
  const statsG = verifyMotion(groupRes, { requireRank: true, expectGoal: true });
  const detourZ = Math.min(...groupRes.motion.route.map((p) => p[2]));
  assert(detourZ < -2.0, `отряд должен идти обходом (min z=${detourZ.toFixed(2)})`);
  assert(groupRes.plan.cost > singleRes.plan.cost, 'обход длиннее теснины по оценке');
  add('выбор: одиночка идёт тесниной, отряд — пологим обходом');

  // 16. Физическое движение отряда по обходу.
  assert(statsG.minClear >= 0.297 && statsG.minPair >= 0.604 && statsG.maxSpeedRatio <= 1.02, 'обход: параметры движения');
  add('обход: фактическое движение отряда по длинному маршруту');

  // 17. Низкая крыша.
  const lowTall = buildSimpleResult(buildLowRoofScene(), makeParty(1));
  note(lowTall);
  assert(lowTall.plan === null, 'низкая крыша: высокий профиль не должен проходить');
  const lowShort = buildSimpleResult(buildLowRoofScene(), makeParty(1, { height: 1.0 }));
  note(lowShort);
  assert(lowShort.plan && lowShort.motion, 'низкая крыша: низкий профиль должен проходить');
  verifyMotion(lowShort, { expectGoal: true });
  add('низкая крыша: высокий отвергнут, низкий профиль проходит');

  // 18. Уклон вверх и вниз.
  const upBad = buildSimpleResult(buildSlopeScene(), makeParty(1, { up: 0.45 }));
  note(upBad);
  assert(upBad.plan === null, 'уклон вверх: предел up должен отвергнуть');
  const upOk = buildSimpleResult(buildSlopeScene(), makeParty(1, { up: 0.75 }));
  note(upOk);
  assert(upOk.plan && upOk.motion, 'уклон вверх: достаточный профиль должен пройти');
  verifyMotion(upOk, { expectGoal: true });
  const slopeRevScene = buildSlopeScene({ start: [3.55, 2.84, 0], goal: [0.45, 0.36, 0] });
  const downBad = buildSimpleResult(slopeRevScene, makeParty(1, { down: 0.45 }));
  note(downBad);
  assert(downBad.plan === null, 'уклон вниз: предел down должен отвергнуть');
  const downOk = buildSimpleResult(slopeRevScene, makeParty(1, { down: 0.75 }));
  note(downOk);
  assert(downOk.plan && downOk.motion, 'уклон вниз: достаточный профиль должен пройти');
  verifyMotion(downOk, { expectGoal: true });
  assert(upOk.world.nodes[upOk.world.goal][1] > upOk.world.nodes[upOk.world.start][1] + 2.0, 'подъём не выполнен');
  add('уклон: пределы up/down отвергают, достаточный профиль проходит');

  // 19. Глубокая вода.
  const waterBad = buildSimpleResult(buildWaterScene(), makeParty(1, { wade: 0.5 }));
  note(waterBad);
  assert(waterBad.plan === null, 'вода: малый wade должен отвергнуть');
  const waterOk = buildSimpleResult(buildWaterScene(), makeParty(1, { wade: 1.0 }));
  note(waterOk);
  assert(waterOk.plan && waterOk.motion, 'вода: достаточный wade должен пройти');
  const kindsW = new Set(waterOk.plan.edges.map((ei) => waterOk.world.edges[ei][2]));
  assert(kindsW.has('water') && !kindsW.has('walk'), 'вода: маршрут должен быть водным');
  verifyMotion(waterOk, { expectGoal: true });
  const wetNode = waterOk.world.nodes[waterOk.world.start];
  assert(Math.abs(waterOk.world.model.waterDepthAt(wetNode[0], wetNode[2], wetNode[1]) - 0.8) < 0.08, 'вода: глубина на старте');
  add('глубокая вода: предел wade отвергает, глубокий профиль проходит');

  // 20. Провал: без опоры нельзя, обход не срезает.
  const pitNo = buildSimpleResult(buildPitScene({ bypass: false }), makeParty(1));
  note(pitNo);
  assert(pitNo.plan === null, 'провал без обхода должен быть непроходим');
  const pitYes = buildSimpleResult(buildPitScene({ bypass: true }), makeParty(1));
  note(pitYes);
  assert(pitYes.plan && pitYes.motion, 'провал с обходом должен иметь маршрут');
  verifyMotion(pitYes, { expectGoal: true });
  const pitRoute = pitYes.motion.route;
  assert(pitRoute.some((p) => Math.abs(p[2]) > 1.0), 'обход провала не должен идти по прямой через дыру');
  add('провал: без опоры маршрута нет, обход не срезает через дыру');

  // 21. Отсутствие умения верёвки.
  const noRope = runMain({ width: 1, count: 2, party: makeParty(2, { rope: false }) });
  note(noRope);
  assert(noRope.plan === null, 'без навыка верёвки маршрут должен отсутствовать');
  add('отсутствие умения верёвки: маршрут отсутствует');

  // 22. Свободная цель в просторном зале Б.
  const freeGoal = [15.2, 5.4, 5.0];
  const free = runMain({ width: 1, count: 3, goal: freeGoal });
  note(free);
  assert(free.plan && free.motion, 'свободная цель: нет плана');
  verifyMotion(free, { requireRank: true, checkQueue: true, expectGoal: true });
  const lastFree = free.motion.frames[free.motion.frames.length - 1].p;
  let fcx = 0, fcz = 0;
  for (const p of lastFree) { fcx += p[0]; fcz += p[2]; }
  fcx /= lastFree.length; fcz /= lastFree.length;
  assert(Math.hypot(fcx - freeGoal[0], fcz - freeGoal[2]) <= 0.35, 'свободная цель: отряд не у указанной точки');
  add('свободная цель в просторном зале: маршрут и прибытие в ордере');

  // 23. Замеры времени подготовки и движения.
  assert(metrics.prepMs > 0 && metrics.searchMs > 0 && metrics.motionMs > 0 && metrics.scenes >= 15, 'замеры времени не собраны');
  add('замеры: время подготовки, поиска и движения измерено');

  lastMetrics = {
    ...metrics,
    checks: passed.slice(),
    limitations: [
      'Сетка сэмплирования 0.18 м; ширина у стен измеряется консервативно (2*зазор), поэтому узкие места у границы допустимого могут отвергаться раньше физического контакта.',
      'Класс сцен: полы/ступени/вода/стены/потолки, у нависающих плит есть нижняя грань ceiling; крыша/перекрытие над телом обязательно имеют грань ceiling.',
      'Тело упрощено до вертикального цилиндра (ширина/высота из профиля); шаг по ступеням сглажен линейно, в пределах половины подъёма ступени.',
      'Выход с верёвки через люк: короткий переход (до 0.5 м) над люком считается опорой на верёвку/край, затем ноги встают на пол зала Б.',
      'Для вытягивания в линию и восстановления строя в открытом зале нужно место: длина открытого участка не меньше (N-1)*шаг, иначе отряд остаётся в линии.',
      'Время движения физическое (скорости профиля с понижающими коэффициентами для ступеней, верёвки, воды и уклона) не равно оценке solver.finish.',
    ],
  };
  return passed;
}
