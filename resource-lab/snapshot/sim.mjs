// Лаборатория ресурсов 01. Чистая модель первого яруса для Node 26.
// Никаких системных вызовов, сети и зависимостей.

const MATERIAL_FLOOR = 1;

const BASE_SITES = 64;
const MAX_DENSITY = 2;
const MAX_CANDIDATES = BASE_SITES * MAX_DENSITY;

const UNIT_GRAMS = [560, 680, 850, 160, 0, 0];
const BASE_UNITS = [6, 5, 4, 8, 0, 0];
const KIND_WEIGHTS = [0.20, 0.20, 0.15, 0.20, 0.10, 0.15];
const WORK_PER_UNIT = [2.4, 2.7, 3.0, 1.2, 0, 0];

export const MODEL = Object.freeze({
  baseSites: BASE_SITES,
  maxCandidates: MAX_CANDIDATES,
  densities: Object.freeze([0.5, 1, 2]),
  regens: Object.freeze([0, 0.05, 0.10, 0.20]),
  rivals: Object.freeze([0, 1, 2]),
  strategies: Object.freeze(['road', 'offroad', 'switch']),
  relocations: Object.freeze(['inplace', 'move']),
  quickSamples: 4,
  fullSamples: 100,
  horizonDays: 10,
  daySeconds: 14400,
  maxTripsPerDay: 4,
  walkSpeed: 1.4,
  searchSideSec: 720,
  switchOverheadSec: 120,
  inspectSec: 2.5,
  cargoLimitG: 4800,
  prospectGrams: 2800,
  rivalTripsPerDay: 2,
  rivalUnitsPerTrip: 3,
  roadShare: 0.45
});

const DX = [1, -1, 0, 0, 1, 1, -1, -1];
const DY = [0, 0, 1, -1, 1, -1, 1, -1];
const DIAG = [0, 0, 0, 0, 1, 1, 1, 1];
const SQRT2 = 1.4142135623730951;

function hash32(a, b, c) {
  let x = (a >>> 0) ^
    Math.imul(((b >>> 0) + 0x9e3779b9) | 0, 0x85ebca6b) ^
    Math.imul(((c >>> 0) + 0x9e3779b9) | 0, 0xc2b2ae35);
  x ^= x >>> 16;
  x = Math.imul(x, 0x7feb352d);
  x ^= x >>> 15;
  x = Math.imul(x, 0x846ca68b);
  x ^= x >>> 16;
  return x >>> 0;
}

function hashString(s) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) | 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function r6(x) {
  if (!Number.isFinite(x)) return 0;
  const v = Math.round(x * 1e6) / 1e6;
  return Object.is(v, -0) ? 0 : v;
}

export function decodeMap(map) {
  if (!map || typeof map !== 'object') throw new Error('map is required');
  const w = Number(map.width) | 0;
  const h = Number(map.height) | 0;
  if (w <= 0 || h <= 0) throw new Error('bad map size');
  const n = w * h;
  const arr = map.tiles;
  if (!Array.isArray(arr) || (arr.length & 1) !== 0) throw new Error('bad tiles');
  const tiles = new Uint8Array(n);
  const counts = [0, 0, 0, 0, 0];
  let cursor = 0;
  for (let i = 0; i < arr.length; i += 2) {
    const num = Math.floor(Number(arr[i]));
    const mat = Math.floor(Number(arr[i + 1]));
    if (!Number.isFinite(num) || !Number.isFinite(mat) || num < 1 || cursor + num > n) {
      throw new Error('bad RLE');
    }
    if (mat < 0 || mat > 4) throw new Error('bad material');
    tiles.fill(mat, cursor, cursor + num);
    counts[mat] += num;
    cursor += num;
  }
  if (cursor !== n) throw new Error('RLE length mismatch');
  const step = Number(map.step_m) > 0 ? Number(map.step_m) : 2.5;
  return { w, h, n, tiles, counts, step, mapId: String(map.map_id || '') };
}

function extractRoutes(map, decoded) {
  const { w, h, n, tiles, step } = decoded;
  if (!Array.isArray(map.routes)) return [];
  const order = ['first', 'second', 'third'];
  const raw = map.routes.slice().sort((a, b) => {
    let ia = order.indexOf(a && a.target);
    let ib = order.indexOf(b && b.target);
    if (ia < 0) ia = 99;
    if (ib < 0) ib = 99;
    return ia - ib;
  });
  const out = [];
  for (const r of raw) {
    if (!r || typeof r !== 'object') continue;
    const spec = r.shortest || r.a || r.b;
    if (!spec || !Array.isArray(spec.cells) || spec.cells.length === 0) continue;
    const cells = [];
    const rawArcs = [];
    let prev = -1;
    let cum = 0;
    for (const value of spec.cells) {
      const c = Math.floor(Number(value));
      if (!Number.isInteger(c) || c < 0 || c >= n) continue;
      if (tiles[c] !== MATERIAL_FLOOR) continue;
      if (prev >= 0) {
        const px = prev % w;
        const py = (prev - px) / w;
        const cx = c % w;
        const cy = (c - cx) / w;
        const dx = cx - px;
        const dy = cy - py;
        if (Math.abs(dx) > 1 || Math.abs(dy) > 1) continue;
        const len = Math.hypot(dx, dy) * step;
        cum += len;
      }
      cells.push(c);
      rawArcs.push(cum);
      prev = c;
    }
    if (cells.length === 0) continue;
    let metres = Number(spec.metres);
    if (!(metres > 0)) metres = Math.max(cum, step);
    const scale = cum > 0 ? metres / cum : 1;
    const arcs = rawArcs.map(v => v * scale);
    const buffer = Number(r.buffer_cells) > 0 ? Math.round(Number(r.buffer_cells)) : 18;
    out.push({
      target: String(r.target || ('route' + out.length)),
      cells,
      arcs,
      metres,
      bufferCells: buffer
    });
  }
  return out;
}

export function buildGeometry(map) {
  const decoded = decodeMap(map);
  const { w, h, n, tiles, counts, step, mapId } = decoded;
  const routes = extractRoutes(map, decoded);
  let entrance = -1;
  if (Array.isArray(map.landmarks)) {
    for (const lm of map.landmarks) {
      if (lm && lm.id === 'mouth' && Number.isFinite(Number(lm.x)) && Number.isFinite(Number(lm.y))) {
        const x = Math.round(Number(lm.x));
        const y = Math.round(Number(lm.y));
        if (x >= 0 && y >= 0 && x < w && y < h) entrance = y * w + x;
        break;
      }
    }
  }
  if (entrance < 0 && routes.length > 0 && routes[0].cells.length > 0) {
    entrance = routes[0].cells[0];
  }
  if (entrance < 0 || entrance >= n || tiles[entrance] !== MATERIAL_FLOOR) {
    throw new Error('entrance is not floor');
  }

  // Связная суша первого яруса: только Floor, восемь направлений.
  const reachable = new Uint8Array(n);
  const queue = new Int32Array(n);
  let qh = 0;
  let qt = 0;
  reachable[entrance] = 1;
  queue[qt++] = entrance;
  while (qh < qt) {
    const cur = queue[qh++];
    const x = cur % w;
    const y = (cur - x) / w;
    for (let k = 0; k < 8; k++) {
      const nx = x + DX[k];
      const ny = y + DY[k];
      if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
      const idx = ny * w + nx;
      if (reachable[idx] || tiles[idx] !== MATERIAL_FLOOR) continue;
      reachable[idx] = 1;
      queue[qt++] = idx;
    }
  }

  // Привязка суши к ближайшему из трёх реальных русел и оценка пути.
  const routeOf = new Int8Array(n);
  routeOf.fill(-1);
  const offSteps = new Int32Array(n);
  offSteps.fill(-1);
  const distM = new Float32Array(n);
  const q2 = new Int32Array(n);
  let h2 = 0;
  let t2 = 0;
  const routeMetres = [];
  let bufferCells = 18;

  for (let r = 0; r < routes.length; r++) {
    routeMetres.push(routes[r].metres);
    if (routes[r].bufferCells > bufferCells) bufferCells = routes[r].bufferCells;
    const cells = routes[r].cells;
    const arcs = routes[r].arcs;
    for (let i = 0; i < cells.length; i++) {
      const c = cells[i];
      if (!reachable[c]) continue;
      if (offSteps[c] === -1) {
        offSteps[c] = 0;
        routeOf[c] = r;
        distM[c] = arcs[i];
        q2[t2++] = c;
      } else if (arcs[i] < distM[c]) {
        distM[c] = arcs[i];
        routeOf[c] = r;
      }
    }
  }
  while (h2 < t2) {
    const cur = q2[h2++];
    const x = cur % w;
    const y = (cur - x) / w;
    const ns = offSteps[cur] + 1;
    const nr = routeOf[cur];
    for (let k = 0; k < 8; k++) {
      const nx = x + DX[k];
      const ny = y + DY[k];
      if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
      const idx = ny * w + nx;
      if (offSteps[idx] !== -1 || !reachable[idx]) continue;
      offSteps[idx] = ns;
      routeOf[idx] = nr;
      distM[idx] = distM[cur] + step * (DIAG[k] ? SQRT2 : 1);
      q2[t2++] = idx;
    }
  }

  let roadCount = 0;
  let farCount = 0;
  for (let c = 0; c < n; c++) {
    if (!reachable[c] || offSteps[c] < 0) continue;
    if (offSteps[c] <= bufferCells) roadCount++;
    else farCount++;
  }
  const roadPool = new Int32Array(roadCount);
  const farPool = new Int32Array(farCount);
  let ri = 0;
  let fi = 0;
  for (let c = 0; c < n; c++) {
    if (!reachable[c] || offSteps[c] < 0) continue;
    if (offSteps[c] <= bufferCells) roadPool[ri++] = c;
    else farPool[fi++] = c;
  }
  let minRouteMetres = Infinity;
  for (const v of routeMetres) if (v > 0 && v < minRouteMetres) minRouteMetres = v;
  if (!Number.isFinite(minRouteMetres)) minRouteMetres = 1;

  return {
    mapId,
    w, h, n, step, tiles, counts,
    entrance, reachable,
    routes, routeMetres, minRouteMetres, bufferCells,
    routeOf, offSteps, distM,
    roadPool, farPool
  };
}

const geometryCache = new WeakMap();

export function getGeometry(map) {
  if (map && typeof map === 'object') {
    const cached = geometryCache.get(map);
    if (cached) return cached;
    const g = buildGeometry(map);
    geometryCache.set(map, g);
    return g;
  }
  return buildGeometry(map);
}

function rollKind(rng) {
  const u = rng();
  let s = 0;
  for (let k = 0; k < KIND_WEIGHTS.length; k++) {
    s += KIND_WEIGHTS[k];
    if (u < s) return k;
  }
  return 5;
}

function pickUniqueCell(geom, rng, wantRoad, used) {
  const primary = wantRoad ? geom.roadPool : geom.farPool;
  const secondary = wantRoad ? geom.farPool : geom.roadPool;
  for (let phase = 0; phase < 2; phase++) {
    const pool = phase === 0 ? primary : secondary;
    if (!pool || pool.length === 0) continue;
    for (let t = 0; t < 24; t++) {
      const c = pool[Math.floor(rng() * pool.length)];
      if (!used.has(c)) return c;
    }
    const start = Math.floor(rng() * pool.length);
    for (let k = 0; k < pool.length; k++) {
      const c = pool[(start + k) % pool.length];
      if (!used.has(c)) return c;
    }
  }
  return -1;
}

function makeDeposit(geom, id, cell, kind, maxUnits) {
  const unitG = UNIT_GRAMS[kind] || 0;
  const maxStockG = maxUnits * unitG;
  const road = geom.offSteps[cell] <= geom.bufferCells;
  return {
    id,
    cell,
    kind,
    unitG,
    maxUnits,
    maxStockG,
    stockG: maxStockG,
    route: geom.routeOf[cell],
    offSteps: geom.offSteps[cell],
    distM: geom.distM[cell],
    corridorRoad: road,
    initialCorridorRoad: road,
    visited: false,
    active: true,
    pending: false,
    depleted: false,
    depletedAtDay: -1
  };
}

export function makeBaseHistory(geom, seed, h) {
  const rng = mulberry32(hash32(seed >>> 0, h >>> 0, 0x51a7f00d));
  const used = new Set();
  const deposits = [];
  const bothPools = geom.roadPool.length > 0 && geom.farPool.length > 0;
  for (let i = 0; i < MAX_CANDIDATES; i++) {
    let wantRoad;
    if (bothPools) wantRoad = rng() < MODEL.roadShare;
    else wantRoad = geom.roadPool.length > 0;
    const cell = pickUniqueCell(geom, rng, wantRoad, used);
    if (cell < 0) throw new Error('no free land for base history');
    used.add(cell);
    const kind = rollKind(rng);
    let maxUnits = 0;
    if (kind < 4) maxUnits = BASE_UNITS[kind] + Math.floor(rng() * 3);
    deposits.push(makeDeposit(geom, i, cell, kind, maxUnits));
  }
  return { deposits };
}

function selectCount(base, density) {
  const want = Math.round(BASE_SITES * Number(density));
  return Math.max(1, Math.min(base.deposits.length, want));
}

function chooseRoadRoute(deps, geom, h) {
  const nr = geom.routes.length;
  if (nr <= 0) return 0;
  const preferred = ((h % nr) + nr) % nr;
  for (const d of deps) {
    if (d.initialCorridorRoad && d.route === preferred) return preferred;
  }
  let bestRoute = -1;
  let bestDist = Infinity;
  for (const d of deps) {
    if (d.initialCorridorRoad && d.distM < bestDist) {
      bestDist = d.distM;
      bestRoute = d.route;
    }
  }
  return bestRoute >= 0 ? bestRoute : preferred;
}

function overheadFor(strategy) {
  if (strategy === 'road') return 0;
  if (strategy === 'offroad') return MODEL.searchSideSec;
  return MODEL.switchOverheadSec;
}

function totalStock(deps) {
  let s = 0;
  for (const d of deps) s += d.stockG;
  return s;
}

function assignDepCell(dep, geom, cell, ctx) {
  const oldCell = dep.cell;
  dep.cell = cell;
  dep.route = geom.routeOf[cell];
  dep.offSteps = geom.offSteps[cell];
  dep.distM = geom.distM[cell];
  dep.corridorRoad = geom.offSteps[cell] <= geom.bufferCells;
  ctx.occupied.add(cell);
  if (ctx.detailed) {
    ctx.relEvents.push({
      day: ctx.currentDay,
      id: dep.id,
      oldCell,
      newCell: cell,
      stockG: dep.stockG
    });
  }
}

function placeRelocated(dep, ctx) {
  const geom = ctx.geom;
  const samePool = dep.initialCorridorRoad ? geom.roadPool : geom.farPool;
  const otherPool = dep.initialCorridorRoad ? geom.farPool : geom.roadPool;
  const oldCell = dep.cell;
  for (let phase = 0; phase < 2; phase++) {
    const pool = phase === 0 ? samePool : otherPool;
    if (!pool || pool.length === 0) continue;
    const attempts = phase === 0 ? 24 : 16;
    for (let t = 0; t < attempts; t++) {
      const cell = pool[Math.floor(ctx.rng() * pool.length)];
      if (cell === oldCell || ctx.occupied.has(cell)) continue;
      assignDepCell(dep, geom, cell, ctx);
      return true;
    }
    const start = Math.floor(ctx.rng() * pool.length);
    for (let k = 0; k < pool.length; k++) {
      const cell = pool[(start + k) % pool.length];
      if (cell === oldCell || ctx.occupied.has(cell)) continue;
      assignDepCell(dep, geom, cell, ctx);
      return true;
    }
  }
  return false;
}

function afterExtraction(dep, day, ctx) {
  if (dep.maxStockG <= 0) return;
  if (dep.active && dep.stockG < dep.unitG - 1e-9 && !dep.depleted) {
    dep.depleted = true;
    dep.depletedAtDay = day;
    if (ctx.relocation === 'move' && ctx.regen > 0) {
      ctx.occupied.delete(dep.cell);
      dep.active = false;
      dep.pending = true;
    }
  }
}

function applyRegen(ctx, day) {
  const r = ctx.regen;
  if (!(r > 0)) return;
  for (const dep of ctx.deps) {
    if (dep.maxStockG <= 0) continue;
    if (dep.pending) {
      if (dep.stockG < dep.maxStockG) {
        dep.stockG = Math.min(dep.maxStockG, dep.stockG + dep.maxStockG * r);
      }
      if (dep.stockG >= dep.unitG - 1e-9) {
        if (placeRelocated(dep, ctx)) {
          dep.active = true;
          dep.pending = false;
          dep.visited = false;
          if (dep.depleted) {
            if (dep.depletedAtDay >= 0) {
              ctx.recoverySum += day - dep.depletedAtDay;
              ctx.recoveryCount++;
            }
            dep.depleted = false;
            dep.depletedAtDay = -1;
          }
        }
      }
    } else if (dep.active) {
      if (dep.stockG < dep.maxStockG) {
        dep.stockG = Math.min(dep.maxStockG, dep.stockG + dep.maxStockG * r);
      }
      if (dep.depleted && dep.stockG >= dep.unitG - 1e-9) {
        if (dep.depletedAtDay >= 0) {
          ctx.recoverySum += day - dep.depletedAtDay;
          ctx.recoveryCount++;
        }
        dep.depleted = false;
        dep.depletedAtDay = -1;
      }
    }
  }
}

function expectedPayload(dep) {
  if (dep.maxStockG <= 0 || !dep.visited) return MODEL.prospectGrams;
  const avail = Math.floor(dep.stockG / dep.unitG + 1e-9);
  const cap = Math.floor(MODEL.cargoLimitG / dep.unitG + 1e-9);
  const units = Math.min(avail, cap);
  return Math.max(1, units * dep.unitG);
}

function estimateWork(dep) {
  if (dep.maxStockG <= 0) return dep.visited ? 0 : MODEL.inspectSec;
  const inspect = dep.visited ? 0 : MODEL.inspectSec;
  if (!dep.visited) return inspect + 4 * WORK_PER_UNIT[dep.kind];
  const avail = Math.floor(dep.stockG / dep.unitG + 1e-9);
  const cap = Math.floor(MODEL.cargoLimitG / dep.unitG + 1e-9);
  return inspect + Math.min(avail, cap) * WORK_PER_UNIT[dep.kind];
}

function selectTarget(ctx, strategy) {
  let best = null;
  let bestScore = 0;
  let bestDist = Infinity;
  const overhead = overheadFor(strategy);
  for (const dep of ctx.deps) {
    if (!dep.active) continue;
    if (strategy === 'road') {
      if (!dep.corridorRoad || dep.route !== ctx.fixedRoute) continue;
    } else if (strategy === 'offroad') {
      if (dep.corridorRoad) continue;
    }
    if (dep.maxStockG <= 0) {
      if (dep.visited) continue;
    } else if (dep.stockG < dep.unitG - 1e-9) {
      continue;
    }
    const travelSec = 2 * dep.distM / MODEL.walkSpeed;
    const denom = Math.max(1, travelSec + overhead + estimateWork(dep));
    const score = expectedPayload(dep) / denom;
    if (score > bestScore + 1e-12 ||
        (Math.abs(score - bestScore) <= 1e-12 && dep.distM < bestDist - 1e-9)) {
      best = dep;
      bestScore = score;
      bestDist = dep.distM;
    }
  }
  return best;
}

function planTrip(ctx, strategy) {
  const target = selectTarget(ctx, strategy);
  const overhead = overheadFor(strategy);
  if (!target) {
    const baseLen = strategy === 'road'
      ? (ctx.geom.routeMetres[ctx.fixedRoute] || ctx.geom.minRouteMetres)
      : ctx.geom.minRouteMetres;
    const travelSec = 2 * baseLen / MODEL.walkSpeed;
    return {
      target: null,
      travelSec,
      overheadSec: overhead,
      inspectSec: 0,
      workSec: 0,
      totalSec: travelSec + overhead,
      units: 0,
      collectGrams: 0,
      fallback: true
    };
  }
  const travelSec = 2 * target.distM / MODEL.walkSpeed;
  const inspectSec = target.visited ? 0 : MODEL.inspectSec;
  let units = 0;
  let collectGrams = 0;
  let workSec = 0;
  if (target.maxStockG > 0 && target.stockG >= target.unitG - 1e-9) {
    const avail = Math.floor(target.stockG / target.unitG + 1e-9);
    const cap = Math.floor(MODEL.cargoLimitG / target.unitG + 1e-9);
    units = Math.min(avail, cap);
    collectGrams = units * target.unitG;
    workSec = units * WORK_PER_UNIT[target.kind];
  }
  return {
    target,
    travelSec,
    overheadSec: overhead,
    inspectSec,
    workSec,
    totalSec: travelSec + overhead + inspectSec + workSec,
    units,
    collectGrams,
    fallback: false
  };
}

function executeTrip(ctx, plan, day, early) {
  const target = plan.target;
  let grams = 0;
  if (target) {
    if (!target.visited) target.visited = true;
    if (plan.units > 0 && target.active && target.maxStockG > 0) {
      const avail = Math.floor(target.stockG / target.unitG + 1e-9);
      const units = Math.min(plan.units, avail);
      if (units > 0) {
        grams = units * target.unitG;
        target.stockG = Math.max(0, target.stockG - grams);
        ctx.squadGrams += grams;
        afterExtraction(target, day, ctx);
      }
    }
  }
  ctx.trips++;
  if (grams <= 0) ctx.emptyTrips++;
  if (grams > ctx.maxTripGrams) ctx.maxTripGrams = grams;
  ctx.timeSec += plan.totalSec;
  if (early) {
    ctx.earlyGrams += grams;
    ctx.earlySec += plan.totalSec;
  } else {
    ctx.lateGrams += grams;
    ctx.lateSec += plan.totalSec;
  }
  return grams;
}

function runRivals(ctx, day) {
  if (ctx.rivals <= 0) return;
  const deps = ctx.deps;
  for (let r = 0; r < ctx.rivals; r++) {
    for (let attempt = 0; attempt < MODEL.rivalTripsPerDay; attempt++) {
      const anyList = [];
      const roadList = [];
      for (const dep of deps) {
        if (dep.active && dep.maxStockG > 0 && dep.stockG >= dep.unitG - 1e-9) {
          anyList.push(dep);
          if (dep.corridorRoad) roadList.push(dep);
        }
      }
      if (anyList.length === 0) return;
      let list = anyList;
      if (roadList.length > 0 && ctx.rng() < 0.65) list = roadList;
      const dep = list[Math.floor(ctx.rng() * list.length)];
      const avail = Math.floor(dep.stockG / dep.unitG + 1e-9);
      const units = Math.min(MODEL.rivalUnitsPerTrip, avail);
      if (units <= 0) continue;
      const g = units * dep.unitG;
      dep.stockG = Math.max(0, dep.stockG - g);
      ctx.rivalGrams += g;
      afterExtraction(dep, day, ctx);
    }
  }
}

export function simulateHistory(geom, base, params, seed, h, opts) {
  const detailed = !!(opts && opts.detailed);
  const density = Number(params.density);
  const regen = Number(params.regen);
  const rivals = Number(params.rivals);
  const strategy = String(params.strategy);
  const relocation = String(params.relocation);

  const count = selectCount(base, density);
  const deps = new Array(count);
  const occupied = new Set();
  for (let i = 0; i < count; i++) {
    const d = Object.assign({}, base.deposits[i]);
    deps[i] = d;
    occupied.add(d.cell);
  }

  const initialSites = [];
  let initialStockG = 0;
  for (const d of deps) {
    if (d.maxStockG > 0) {
      initialSites.push({ cell: d.cell, corridorRoad: d.initialCorridorRoad });
      initialStockG += d.stockG;
    }
  }

  const scenarioKey = density + '|' + regen + '|' + rivals + '|' + strategy + '|' + relocation;
  const ctx = {
    geom,
    deps,
    occupied,
    detailed,
    currentDay: 0,
    regen,
    rivals,
    strategy,
    relocation,
    rng: mulberry32(hash32(seed >>> 0, h >>> 0, hashString(scenarioKey))),
    fixedRoute: strategy === 'road' ? chooseRoadRoute(deps, geom, h) : -1,
    squadGrams: 0,
    rivalGrams: 0,
    timeSec: 0,
    trips: 0,
    emptyTrips: 0,
    earlyGrams: 0,
    earlySec: 0,
    lateGrams: 0,
    lateSec: 0,
    recoverySum: 0,
    recoveryCount: 0,
    maxTripGrams: 0,
    relEvents: []
  };

  const timeline = detailed ? [initialStockG] : null;
  const half = MODEL.horizonDays / 2;
  for (let day = 1; day <= MODEL.horizonDays; day++) {
    ctx.currentDay = day;
    applyRegen(ctx, day);
    let dayRemaining = MODEL.daySeconds;
    let tripsToday = 0;
    while (tripsToday < MODEL.maxTripsPerDay) {
      const plan = planTrip(ctx, strategy);
      if (tripsToday > 0 && plan.totalSec > dayRemaining + 1e-9) break;
      executeTrip(ctx, plan, day, day <= half);
      dayRemaining -= plan.totalSec;
      tripsToday++;
      if (dayRemaining <= 1e-9) break;
    }
    runRivals(ctx, day);
    if (detailed) timeline.push(totalStock(deps));
  }

  const activeByCell = new Map();
  for (const d of deps) if (d.active) activeByCell.set(d.cell, d);
  let roadTotal = 0;
  let roadDep = 0;
  let farTotal = 0;
  let farDep = 0;
  for (const site of initialSites) {
    const cur = activeByCell.get(site.cell);
    const usable = !!(cur && cur.maxStockG > 0 && cur.stockG >= cur.unitG - 1e-9);
    if (site.corridorRoad) {
      roadTotal++;
      if (!usable) roadDep++;
    } else {
      farTotal++;
      if (!usable) farDep++;
    }
  }
  const finalStockG = totalStock(deps);
  const timeHours = ctx.timeSec / 3600;
  const metrics = {
    squadGrams: ctx.squadGrams,
    rivalGrams: ctx.rivalGrams,
    timeSec: ctx.timeSec,
    trips: ctx.trips,
    emptyTrips: ctx.emptyTrips,
    days: MODEL.horizonDays,
    rate: timeHours > 0 ? ctx.squadGrams / timeHours : 0,
    empty: ctx.trips > 0 ? ctx.emptyTrips / ctx.trips : 0,
    recoverySum: ctx.recoverySum,
    recoveryCount: ctx.recoveryCount,
    recoveryDays: ctx.recoveryCount > 0 ? ctx.recoverySum / ctx.recoveryCount : 0,
    earlyGrams: ctx.earlyGrams,
    earlySec: ctx.earlySec,
    lateGrams: ctx.lateGrams,
    lateSec: ctx.lateSec,
    depletionRoad: roadTotal > 0 ? roadDep / roadTotal : 0,
    depletionFar: farTotal > 0 ? farDep / farTotal : 0,
    initialStockG,
    finalStockG,
    maxTripGrams: ctx.maxTripGrams
  };
  return {
    metrics,
    deposits: detailed ? deps : null,
    timeline,
    relocationEvents: detailed ? ctx.relEvents : null
  };
}

function simulateRow(geom, bases, params, seed) {
  const n = bases.length;
  let trips = 0;
  let days = 0;
  let emptyTrips = 0;
  let squadG = 0;
  let rivalG = 0;
  let timeSec = 0;
  let earlyG = 0;
  let earlySec = 0;
  let lateG = 0;
  let lateSec = 0;
  let recoverySum = 0;
  let recoveryCount = 0;
  let depRoadSum = 0;
  let depFarSum = 0;
  let maxTripGrams = 0;
  const rates = new Array(n);
  for (let h = 0; h < n; h++) {
    const res = simulateHistory(geom, bases[h], params, seed, h);
    const m = res.metrics;
    rates[h] = m.rate;
    trips += m.trips;
    days += m.days;
    emptyTrips += m.emptyTrips;
    squadG += m.squadGrams;
    rivalG += m.rivalGrams;
    timeSec += m.timeSec;
    earlyG += m.earlyGrams;
    earlySec += m.earlySec;
    lateG += m.lateGrams;
    lateSec += m.lateSec;
    recoverySum += m.recoverySum;
    recoveryCount += m.recoveryCount;
    depRoadSum += m.depletionRoad;
    depFarSum += m.depletionFar;
    if (m.maxTripGrams > maxTripGrams) maxTripGrams = m.maxTripGrams;
  }
  const totalHours = timeSec / 3600;
  const rate = totalHours > 0 ? squadG / totalHours : 0;
  let varSum = 0;
  for (let i = 0; i < n; i++) {
    const diff = rates[i] - rate;
    varSum += diff * diff;
  }
  const rateSd = n > 0 ? Math.sqrt(varSum / n) : 0;
  const empty = trips > 0 ? emptyTrips / trips : 0;
  const depletionRoad = n > 0 ? depRoadSum / n : 0;
  const depletionFar = n > 0 ? depFarSum / n : 0;
  const recoveryDays = recoveryCount > 0 ? recoverySum / recoveryCount : 0;
  const earlyRate = earlySec > 0 ? earlyG / (earlySec / 3600) : 0;
  const lateRate = lateSec > 0 ? lateG / (lateSec / 3600) : 0;
  const repeatGain = earlyRate > 1e-9 ? (lateRate - earlyRate) / earlyRate : 0;
  const rivalShare = (squadG + rivalG) > 0 ? rivalG / (squadG + rivalG) : 0;
  return {
    density: params.density,
    regen: params.regen,
    rivals: params.rivals,
    strategy: params.strategy,
    relocation: params.relocation,
    rate: r6(rate),
    empty: r6(empty),
    samples: n,
    trips,
    days,
    rateSd: r6(rateSd),
    depletionRoad: r6(depletionRoad),
    depletionFar: r6(depletionFar),
    recoveryDays: r6(recoveryDays),
    recoveryEvents: recoveryCount,
    repeatGain: r6(repeatGain),
    earlyRate: r6(earlyRate),
    lateRate: r6(lateRate),
    rivalShare: r6(rivalShare),
    squadKg: r6(n > 0 ? squadG / n / 1000 : 0),
    maxTripGrams: r6(maxTripGrams)
  };
}

function meanRate(rows, pred) {
  let sum = 0;
  let n = 0;
  for (const r of rows) {
    if (pred(r)) {
      sum += r.rate;
      n++;
    }
  }
  return n > 0 ? sum / n : 0;
}

function meanOf(rows, pred, key) {
  let sum = 0;
  let n = 0;
  for (const r of rows) {
    if (pred(r)) {
      sum += r[key];
      n++;
    }
  }
  return n > 0 ? sum / n : 0;
}

function fmtInt(x) {
  return String(Math.round(Number.isFinite(x) ? x : 0));
}

function fmtPct(x) {
  return String(Math.round((Number.isFinite(x) ? x : 0) * 100)) + '%';
}

function buildSummary(rows, mode, geom) {
  const best = rows.reduce((a, b) => (b.rate > a.rate ? b : a), rows[0]);
  const worst = rows.reduce((a, b) => (b.rate < a.rate ? b : a), rows[0]);
  const rLow = meanRate(rows, r => r.density === 0.5);
  const rHigh = meanRate(rows, r => r.density === 2);
  const eLow = meanOf(rows, r => r.density === 0.5, 'empty');
  const eHigh = meanOf(rows, r => r.density === 2, 'empty');
  const r0 = meanRate(rows, r => r.regen === 0);
  const rFast = meanRate(rows, r => r.regen === 0.20);
  const e0 = meanOf(rows, r => r.regen === 0, 'empty');
  const eFast = meanOf(rows, r => r.regen === 0.20, 'empty');
  const riv0 = meanRate(rows, r => r.rivals === 0);
  const riv2 = meanRate(rows, r => r.rivals === 2);
  const eRiv0 = meanOf(rows, r => r.rivals === 0, 'empty');
  const eRiv2 = meanOf(rows, r => r.rivals === 2, 'empty');
  const sRoad = meanRate(rows, r => r.strategy === 'road');
  const sOff = meanRate(rows, r => r.strategy === 'offroad');
  const sSwitch = meanRate(rows, r => r.strategy === 'switch');
  const relIn = meanRate(rows, r => r.regen > 0 && r.relocation === 'inplace');
  const relMove = meanRate(rows, r => r.regen > 0 && r.relocation === 'move');
  const relInD = meanOf(rows, r => r.regen > 0 && r.relocation === 'inplace', 'depletionRoad');
  const relMoveD = meanOf(rows, r => r.regen > 0 && r.relocation === 'move', 'depletionRoad');
  const minSd = Math.min.apply(null, rows.map(r => r.rateSd));
  const maxSd = Math.max.apply(null, rows.map(r => r.rateSd));
  const minEm = Math.min.apply(null, rows.map(r => r.empty));
  const maxEm = Math.max.apply(null, rows.map(r => r.empty));
  let roadWins = 0;
  let offWins = 0;
  let switchWins = 0;
  let cells = 0;
  const groups = new Map();
  for (const r of rows) {
    const key = r.density + '|' + r.regen + '|' + r.rivals + '|' + r.relocation;
    let g = groups.get(key);
    if (!g) {
      g = {};
      groups.set(key, g);
    }
    g[r.strategy] = r;
  }
  for (const g of groups.values()) {
    if (!g.road || !g.offroad || !g.switch) continue;
    cells++;
    const bestS = g.road.rate >= g.offroad.rate && g.road.rate >= g.switch.rate
      ? 'road'
      : (g.offroad.rate >= g.switch.rate ? 'offroad' : 'switch');
    if (bestS === 'road') roadWins++;
    else if (bestS === 'offroad') offWins++;
    else switchWins++;
  }
  const modeLabel = mode === 'full' ? 'полный' : 'быстрый';
  const id = (geom && geom.mapId) ? geom.mapId : '';
  const text =
    'Ярус ' + id + ' (' + modeLabel + '): ' + rows.length + ' сценариев, истории с дорогой туда-обратно и повторами. ' +
    'Плотность 0.5→2: ' + fmtInt(rLow) + '→' + fmtInt(rHigh) + ' г/ч, пустые ' + fmtPct(eLow) + '→' + fmtPct(eHigh) + '; ' +
    'восполнение 0→0.20/сут: ' + fmtInt(r0) + '→' + fmtInt(rFast) + ' г/ч, пустые ' + fmtPct(e0) + '→' + fmtPct(eFast) + '; ' +
    'соперники 0→2: ' + fmtInt(riv0) + '→' + fmtInt(riv2) + ' г/ч, пустые ' + fmtPct(eRiv0) + '→' + fmtPct(eRiv2) + '; ' +
    'стратегии road ' + fmtInt(sRoad) + ', offroad ' + fmtInt(sOff) + ', switch ' + fmtInt(sSwitch) + ' г/ч, ' +
    'побед по ячейкам road ' + roadWins + ', offroad ' + offWins + ', switch ' + switchWins + ' из ' + cells + '; ' +
    'перенос при положительном темпе: inplace ' + fmtInt(relIn) + ' (истощение у дорог ' + fmtPct(relInD) + '), move ' + fmtInt(relMove) + ' (' + fmtPct(relMoveD) + ') г/ч; ' +
    'крайности: максимум ' + fmtInt(best.rate) + ' г/ч [' + best.strategy + ', плотность ' + best.density + ', темп ' + best.regen + ', соперники ' + best.rivals + ', ' + best.relocation + '], ' +
    'минимум ' + fmtInt(worst.rate) + ' г/ч [' + worst.strategy + ', плотность ' + worst.density + ', темп ' + worst.regen + ', соперники ' + worst.rivals + ', ' + worst.relocation + ']; ' +
    'разброс SD ' + fmtInt(minSd) + '–' + fmtInt(maxSd) + ' г/ч, пустые ' + fmtPct(minEm) + '–' + fmtPct(maxEm) + '. ' +
    'Ускоренный темп 0.20/сут — проверочная гипотеза на том же первом ярусе, не карта глубоких ярусов; модель приближённая.';
  return text;
}

function bar(value, unit) {
  if (!(value > 0) || !(unit > 0)) return '·';
  const n = Math.max(1, Math.min(12, Math.round(value / unit)));
  let s = '';
  for (let i = 0; i < n; i++) s += '█';
  return s;
}

function buildChart(rows) {
  const groups = [
    ['стратегия', MODEL.strategies.map(v => [v, meanRate(rows, r => r.strategy === v)])],
    ['темп', MODEL.regens.map(v => [String(v), meanRate(rows, r => r.regen === v)])],
    ['соперники', MODEL.rivals.map(v => [String(v), meanRate(rows, r => r.rivals === v)])],
    ['плотность', MODEL.densities.map(v => [String(v), meanRate(rows, r => r.density === v)])],
    ['перенос', MODEL.relocations.map(v => [v, meanRate(rows, r => r.regen > 0 && r.relocation === v)])]
  ];
  let maxVal = 0;
  for (const g of groups) for (const pair of g[1]) if (pair[1] > maxVal) maxVal = pair[1];
  if (!(maxVal > 0)) maxVal = 1;
  const unit = maxVal / 10;
  const parts = [];
  for (const g of groups) {
    const items = [];
    for (const pair of g[1]) {
      items.push(pair[0] + '=' + fmtInt(pair[1]) + bar(pair[1], unit));
    }
    parts.push(g[0] + ': ' + items.join(' | '));
  }
  return 'Добыча отряда, г/ч (среднее по строкам): ' + parts.join(' ; ') +
    '. Легенда: один блок █ ≈ ' + fmtInt(unit) + ' г/ч; · = 0; rate — г/ч с дорогой туда и обратно, ' +
    'empty — доля пустых походов; перенос показан только при положительном темпе.';
}

export function run(map, mode, seed) {
  if (mode !== 'quick' && mode !== 'full') throw new Error('mode must be quick or full');
  if (!Number.isInteger(seed)) throw new Error('seed must be integer');
  const geom = getGeometry(map);
  const n = mode === 'quick' ? MODEL.quickSamples : MODEL.fullSamples;
  const bases = new Array(n);
  for (let h = 0; h < n; h++) bases[h] = makeBaseHistory(geom, seed, h);
  const rows = [];
  for (const density of MODEL.densities) {
    for (const regen of MODEL.regens) {
      for (const rivals of MODEL.rivals) {
        for (const strategy of MODEL.strategies) {
          for (const relocation of MODEL.relocations) {
            const params = { density, regen, rivals, strategy, relocation };
            rows.push(simulateRow(geom, bases, params, seed));
          }
        }
      }
    }
  }
  let histories = 0;
  let trips = 0;
  let days = 0;
  for (const r of rows) {
    histories += r.samples;
    trips += r.trips;
    days += r.days;
  }
  const summary = buildSummary(rows, mode, geom);
  const chart = buildChart(rows);
  return {
    map_id: String(map && map.map_id ? map.map_id : geom.mapId),
    histories,
    trips,
    days,
    rows,
    summary,
    chart
  };
}
