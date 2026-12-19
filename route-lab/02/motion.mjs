// Исполнение приказа: непрерывное движение реальных тел по найденному маршруту.
// Модуль не знает сценариев и осей: только измеренная геометрия (world.model),
// профили людей и результат plan() из solver.mjs.

function segDir(a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
  const h = Math.hypot(dx, dz);
  return {
    dx, dy, dz,
    h,
    tx: h > 1e-9 ? dx / h : 0,
    tz: h > 1e-9 ? dz / h : 0,
    nx: h > 1e-9 ? -dz / h : 0,
    nz: h > 1e-9 ? dx / h : 0,
  };
}

function buildGuide(world, party, plan) {
  const nodes = world.nodes;
  const edges = world.edges;
  const planEdges = plan.edges || [];
  const rawPts = [];
  const rawKinds = [];
  let cur = world.start;
  rawPts.push(nodes[cur]);
  for (let i = 0; i < planEdges.length; i++) {
    const e = edges[planEdges[i]];
    if (!e) throw new Error('motion: plan edge index out of range');
    if (e[0] !== cur) throw new Error('motion: разрыв маршрута в плане');
    cur = e[1];
    rawPts.push(nodes[cur]);
    rawKinds.push(e[2]);
  }
  if (cur !== world.goal) throw new Error('motion: маршрут не заканчивается в goal');

  const maxW = Math.max(...party.map((p) => p.width));
  const maxH = Math.max(...party.map((p) => p.height));
  const radius = maxW / 2;
  const needR = radius + 0.045;
  const minUp = Math.min(...party.map((p) => p.up));
  const minDown = Math.min(...party.map((p) => p.down));
  const minWade = Math.min(...party.map((p) => p.wade));
  const model = world.model;

  function validSegment(a, b, kind) {
    const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
    const len = Math.hypot(dx, dy, dz);
    if (len < 1e-7) return true;
    const n = Math.max(1, Math.ceil(len / 0.1));
    const slope = Math.abs(dy) / Math.max(1e-9, Math.hypot(dx, dz));
    if (kind === 'walk' || kind === 'water') {
      if (dy > 1e-6 && slope > minUp + 1e-5) return false;
      if (dy < -1e-6 && slope > minDown + 1e-5) return false;
    }
    for (let k = 0; k <= n; k++) {
      const t = k / n;
      const x = a[0] + dx * t;
      const y = a[1] + dy * t;
      const z = a[2] + dz * t;
      if (model.obstacleClearance(x, z, y, maxH + 0.03) < needR) return false;
      if (kind === 'stairs') {
        const sup = model.supportAt(x, z, y, 0.24, 0.24, false);
        if (!sup || Math.abs(sup.y - y) > 0.235) return false;
      } else {
        const sup = model.supportAt(x, z, y, 0.22, 0.22, true);
        if (!sup || Math.abs(sup.y - y) > 0.14) return false;
        const wd = model.waterDepthAt(x, z, sup.y);
        if (kind === 'walk') {
          if (wd > 0.03) return false;
        } else {
          if (wd > minWade + 1e-5) return false;
        }
      }
    }
    return true;
  }

  const pts = [];
  const segKinds = [];
  if (rawPts.length === 1) {
    pts.push(rawPts[0]);
  } else {
    let gs = 0;
    while (gs < rawKinds.length) {
      let ge = gs;
      while (ge < rawKinds.length && rawKinds[ge] === rawKinds[gs]) ge++;
      const kind = rawKinds[gs];
      const grp = rawPts.slice(gs, ge + 1);
      let chain;
      if (kind === 'rope' || grp.length <= 2) {
        chain = grp;
      } else {
        chain = [grp[0]];
        let i = 0;
        while (i < grp.length - 1) {
          let lastGood = i + 1;
          for (let j = i + 2; j < grp.length; j++) {
            if (validSegment(grp[i], grp[j], kind)) lastGood = j;
            else break;
          }
          chain.push(grp[lastGood]);
          i = lastGood;
        }
      }
      if (pts.length === 0) {
        pts.push(chain[0]);
        for (let k = 1; k < chain.length; k++) {
          segKinds.push(kind);
          pts.push(chain[k]);
        }
      } else {
        for (let k = 1; k < chain.length; k++) {
          segKinds.push(kind);
          pts.push(chain[k]);
        }
      }
      gs = ge;
    }
  }
  if (segKinds.length !== pts.length - 1) throw new Error('motion: несогласованный guide');
  // Точные точки приказа (если они лежат на опоре) вместо ближайших узлов сетки:
  // это сохраняет заданную цель, не меняя измеренный маршрут.
  if (pts.length >= 2) {
    for (const item of [[0, world.startPoint], [pts.length - 1, world.goalPoint]]) {
      const idx = item[0], ep = item[1];
      if (!ep) continue;
      const cur = pts[idx];
      if (Math.hypot(ep[0] - cur[0], ep[1] - cur[1], ep[2] - cur[2]) <= 0.6) {
        pts[idx] = [ep[0], ep[1], ep[2]];
      }
    }
  }

  const segs = [];
  let cum = 0;
  for (let i = 0; i < segKinds.length; i++) {
    const a = pts[i], b = pts[i + 1];
    const d = segDir(a, b);
    const len = Math.hypot(d.dx, d.dy, d.dz);
    segs.push({
      a, b, kind: segKinds[i], len,
      dx: d.dx, dy: d.dy, dz: d.dz,
      h: d.h, tx: d.tx, tz: d.tz, nx: d.nx, nz: d.nz,
      c0: cum, c1: cum + len,
    });
    cum += len;
  }
  const L = cum;

  function findSeg(s) {
    if (segs.length === 0) return null;
    if (s <= 0) return 0;
    if (s >= L) return segs.length - 1;
    let lo = 0, hi = segs.length - 1;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (segs[mid].c1 < s) lo = mid + 1;
      else hi = mid;
    }
    return lo;
  }

  function sample(s) {
    if (segs.length === 0) {
      return { x: rawPts[0][0], y: rawPts[0][1], z: rawPts[0][2], tx: 1, tz: 0, nx: 0, nz: 1, kind: 'walk', seg: null };
    }
    const sc = Math.min(L, Math.max(0, s));
    const idx = findSeg(sc);
    const sg = segs[idx];
    const t = sg.len > 1e-12 ? (sc - sg.c0) / sg.len : 0;
    return {
      x: sg.a[0] + sg.dx * t,
      y: sg.a[1] + sg.dy * t,
      z: sg.a[2] + sg.dz * t,
      tx: sg.tx, tz: sg.tz, nx: sg.nx, nz: sg.nz,
      kind: sg.kind, seg: sg,
    };
  }

  return { pts, segs, L, sample, kindAt: (s) => { const q = sample(s); return q.kind; } };
}

export function execute(world, party, plan, options = {}) {
  if (!world || !world.model) throw new Error('motion: world.model required');
  if (!Array.isArray(party) || party.length === 0) throw new Error('motion: party required');
  if (!plan) throw new Error('motion: plan required');
  const model = world.model;
  const N = party.length;
  const dt = options.dt !== undefined ? options.dt : 0.1;
  const maxSteps = options.maxSteps !== undefined ? options.maxSteps : 8000;
  const maxW = Math.max(...party.map((p) => p.width));
  const maxH = Math.max(...party.map((p) => p.height));
  const radius = maxW / 2;
  const S = Math.SQRT2 * (maxW + 0.08);
  const minSpeed = Math.min(...party.map((p) => p.speed));
  const minWade = Math.min(...party.map((p) => p.wade));
  const guide = buildGuide(world, party, plan);
  const L = guide.L;
  const offsets = [];
  for (let i = 0; i < N; i++) offsets.push((i - (N - 1) / 2) * S);

  function rankFitsAt(s) {
    if (N <= 1) return false;
    const q = guide.sample(s);
    if (q.kind !== 'walk' || q.seg === null || q.seg.h < 0.05) return false;
    for (let i = 0; i < N; i++) {
      const o = offsets[i];
      const x = q.x + q.nx * o;
      const z = q.z + q.nz * o;
      const y = q.y;
      const sup = model.supportAt(x, z, y, 0.18, 0.18, true);
      if (!sup || Math.abs(sup.y - y) > 0.12) return false;
      if (model.waterDepthAt(x, z, sup.y) > 0.03) return false;
      if (model.obstacleClearance(x, z, y, maxH + 0.03) < radius + 0.03) return false;
    }
    return true;
  }

  // Поиск узких/замкнутых интервалов по всей длине пути.
  const fileLen = (N - 1) * S;
  let hasClosed = false;
  let firstClosed = 0, lastClosed = 0;
  let allRankFits = N > 1;
  if (N > 1) {
    const ds = 0.1;
    const count = Math.max(1, Math.ceil(L / ds));
    for (let k = 0; k <= count; k++) {
      const s = Math.min(L, k * L / count);
      const fits = rankFitsAt(s);
      if (!fits) {
        allRankFits = false;
        if (!hasClosed) {
          hasClosed = true;
          firstClosed = s;
        }
        lastClosed = s;
      }
    }
    if (hasClosed && firstClosed === 0 && lastClosed === L) allRankFits = false;
  }

  const sections = [];
  {
    let i = 0;
    while (i < guide.segs.length) {
      const sg = guide.segs[i];
      if (sg.kind === 'stairs' || sg.kind === 'rope') {
        const kind = sg.kind;
        const a = sg.c0;
        let b = sg.c1;
        let j = i + 1;
        while (j < guide.segs.length && guide.segs[j].kind === kind) {
          b = guide.segs[j].c1;
          j++;
        }
        const exitMargin = kind === 'rope' ? (maxW + 0.55) : (maxW + 0.25);
        sections.push({ kind, a, b, exitMargin, waitDist: S });
        i = j;
      } else i++;
    }
  }

  let sMergeEnd = 0;
  let sExit = 0;
  let sPivot = L;
  let canFanout = false;
  let rankAll = false;
  if (N === 1) {
    // одиночка: без строя и перестроений, только очередь на секциях
  } else if (!hasClosed && allRankFits) {
    rankAll = true;
  } else if (hasClosed) {
    sMergeEnd = Math.max(0, firstClosed - 0.12);
    sExit = Math.min(L, lastClosed + maxW + 0.55);
    if (L - sExit >= fileLen + 0.02) {
      sPivot = sExit + fileLen;
      canFanout = true;
    } else if (L - lastClosed >= fileLen + 0.08) {
      // места после выхода мало, но в просторном зале можно развернуться прямо у цели:
      // последний участник уже стоит на открытом полу за пределами замкнутого участка
      sPivot = L;
      canFanout = true;
    } else {
      sPivot = L;
      canFanout = false;
    }
  } else {
    // нет замкнутых участков, но строй не везде помещается: сформируем линию сразу
    sPivot = L;
    canFanout = false;
  }

  function terrainSpeed(s, base) {
    const q = guide.sample(s);
    if (q.kind === 'stairs') return base * 0.55;
    if (q.kind === 'rope') return base * 0.38;
    if (q.kind === 'water') {
      const d = model.waterDepthAt(q.x, q.z, q.y);
      return base * Math.max(0.3, 1 / (1 + 2 * Math.max(0, d)));
    }
    if (q.seg) {
      const sl = Math.abs(q.seg.dy) / Math.max(1e-9, q.seg.h);
      return base / (1 + 0.45 * sl);
    }
    return base;
  }
  function groupSpeedAt(s) {
    let v = Infinity;
    for (let i = 0; i < N; i++) {
      const vi = terrainSpeed(s, party[i].speed);
      if (vi < v) v = vi;
    }
    return v;
  }

  let phase = 'init';
  let theta = 0;
  let alpha = 0;
  let sRef = 0;
  const actual = new Array(N).fill(0);
  if (N === 1) {
    phase = 'single';
  } else if (rankAll) {
    phase = 'rank';
    sRef = 0;
  } else if (hasClosed) {
    if (sMergeEnd < fileLen + 0.02) {
      throw new Error('motion: недостаточно открытого места в начале для вытягивания в линию');
    }
    phase = 'merge';
    theta = 0;
    sRef = 0;
    for (let i = 0; i < N; i++) actual[i] = 0;
  } else {
    phase = 'travel';
    sRef = 0;
    for (let i = 0; i < N; i++) actual[i] = 0;
  }

  function inSectionWindow(idx, sec, arr) {
    for (let j = 0; j < N; j++) {
      if (j === idx) continue;
      const sj = arr[j];
      if (sj >= sec.a - 1e-7 && sj < sec.b + sec.exitMargin) return true;
    }
    return false;
  }

  function positionsForCurrent() {
    const arr = [];
    if (phase === 'merge') {
      const sn = Math.sin(theta), cs = Math.cos(theta);
      for (let i = 0; i < N; i++) {
        const si = (sMergeEnd - i * S) * sn;
        actual[i] = si;
        const q = guide.sample(si);
        const o = offsets[i] * cs;
        arr.push([q.x + q.nx * o, q.y, q.z + q.nz * o]);
      }
    } else if (phase === 'travel' || phase === 'single') {
      for (let i = 0; i < N; i++) {
        const q = guide.sample(actual[i]);
        arr.push([q.x, q.y, q.z]);
      }
    } else if (phase === 'fanout') {
      const ca = Math.cos(alpha), sa = Math.sin(alpha);
      for (let i = 0; i < N; i++) {
        const si = sPivot - i * S * ca;
        actual[i] = si;
        const q = guide.sample(si);
        const o = offsets[i] * sa;
        arr.push([q.x + q.nx * o, q.y, q.z + q.nz * o]);
      }
    } else if (phase === 'rank') {
      for (let i = 0; i < N; i++) {
        const q = guide.sample(sRef);
        const o = offsets[i];
        actual[i] = sRef;
        arr.push([q.x + q.nx * o, q.y, q.z + q.nz * o]);
      }
    } else {
      for (let i = 0; i < N; i++) arr.push([world.nodes[world.start][0], world.nodes[world.start][1], world.nodes[world.start][2]]);
    }
    return arr;
  }

  const frames = [];
  const trace = [];
  const phaseTrace = [];
  let step = 0;
  function pushFrame() {
    const t = Math.round(step * dt * 1e6) / 1e6;
    const p = positionsForCurrent();
    frames.push({ t, p });
    trace.push({ t, phase, s: actual.slice() });
  }
  pushFrame();
  phaseTrace.push({ step: 0, phase });

  let done = false;
  let stallSteps = 0;
  while (!done && step < maxSteps) {
    step++;
    const t = step * dt;
    if (phase === 'merge') {
      const omega = (minSpeed * 0.85) / Math.max(sMergeEnd, Math.abs(offsets[0]) + S);
      theta = Math.min(Math.PI / 2, theta + omega * dt);
      if (theta >= Math.PI / 2 - 1e-12) {
        theta = Math.PI / 2;
        sRef = sMergeEnd;
        for (let i = 0; i < N; i++) actual[i] = sMergeEnd - i * S;
        phase = 'travel';
        phaseTrace.push({ step, phase, t });
      }
    } else if (phase === 'travel') {
      const vRef = groupSpeedAt(sRef);
      sRef = Math.min(sPivot, sRef + vRef * dt);
      const before = actual.slice();
      for (let i = 0; i < N; i++) {
        let target = Math.max(0, sRef - i * S);
        let desired = Math.min(target, actual[i] + terrainSpeed(actual[i], party[i].speed) * dt);
        if (desired < actual[i]) desired = actual[i];
        if (i > 0) {
          const bound = actual[i - 1] - S;
          if (desired > bound) desired = Math.max(actual[i], bound);
        }
        for (let k = 0; k < sections.length; k++) {
          const sec = sections[k];
          if (actual[i] < sec.a - 1e-7) {
            const waitPos = Math.max(0, sec.a - sec.waitDist);
            if (desired > waitPos && inSectionWindow(i, sec, actual)) {
              desired = Math.min(desired, Math.max(actual[i], waitPos));
            }
          }
        }
        if (desired > sPivot) desired = sPivot;
        actual[i] = Math.max(actual[i], desired);
      }
      let reached = sRef >= sPivot - 1e-7;
      if (reached) {
        for (let i = 0; i < N; i++) {
          if (actual[i] < Math.max(0, sPivot - i * S) - 1e-4) {
            reached = false;
            break;
          }
        }
      }
      if (reached) {
        if (canFanout) {
          phase = 'fanout';
          alpha = 0;
          phaseTrace.push({ step, phase, t });
        } else {
          // без места для разворота в шеренгу остаёмся в линии у цели
          done = true;
          phaseTrace.push({ step, phase, t });
        }
      } else if (!canFanout && sRef >= sPivot - 1e-7) {
        let moved = false;
        for (let i = 0; i < N; i++) if (actual[i] > before[i] + 1e-7) { moved = true; break; }
        if (!moved) stallSteps++;
        else stallSteps = 0;
        if (stallSteps >= 25) {
          // Места после выхода из узости не хватает даже на линию до цели:
          // останавливаемся без зависания (строй не восстанавливается — нет места).
          done = true;
          phaseTrace.push({ step, phase: 'limited', t });
        }
      }
    } else if (phase === 'fanout') {
      const omega = (minSpeed * 0.85) / Math.max(fileLen, 1e-6);
      alpha = Math.min(Math.PI / 2, alpha + omega * dt);
      if (alpha >= Math.PI / 2 - 1e-12) {
        alpha = Math.PI / 2;
        for (let i = 0; i < N; i++) actual[i] = sPivot;
        sRef = sPivot;
        phase = 'rank';
        phaseTrace.push({ step, phase, t });
      }
    } else if (phase === 'rank') {
      const v = groupSpeedAt(sRef);
      sRef = Math.min(L, sRef + v * dt);
      if (sRef >= L - 1e-9) {
        sRef = L;
        done = true;
        phaseTrace.push({ step, phase: 'done', t });
      }
    } else if (phase === 'single') {
      const v = terrainSpeed(actual[0], party[0].speed);
      let desired = Math.min(L, actual[0] + v * dt);
      for (let k = 0; k < sections.length; k++) {
        const sec = sections[k];
        if (actual[0] < sec.a - 1e-7) {
          const waitPos = Math.max(0, sec.a - sec.waitDist);
          if (desired > waitPos && inSectionWindow(0, sec, actual)) {
            desired = Math.min(desired, Math.max(actual[0], waitPos));
          }
        }
      }
      actual[0] = Math.max(actual[0], desired);
      if (actual[0] >= L - 1e-9) {
        actual[0] = L;
        done = true;
        phaseTrace.push({ step, phase: 'done', t });
      }
    } else {
      done = true;
    }
    pushFrame();
  }
  if (!done) throw new Error('motion: превышено время исполнения приказа');

  return {
    frames,
    trace,
    route: guide.pts.map((p) => [p[0], p[1], p[2]]),
    duration: Math.round(step * dt * 1e6) / 1e6,
    guide,
    phaseTrace,
    sections,
    spacing: S,
    offsets,
    setup: { L, hasClosed, firstClosed, lastClosed, sMergeEnd, sExit, sPivot, canFanout, rankAll },
  };
}
