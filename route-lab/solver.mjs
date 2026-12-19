export function compile(world) {
  const TOL = 1e-9;
  const CACHE_MAX = 4096;
  const CACHE_EDGES_MAX = 2000000;
  const nodes = world.nodes;
  const edges = world.edges;
  const n = nodes.length;
  const m0 = edges.length;

  const nx = new Float64Array(n);
  const ny = new Float64Array(n);
  const nz = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const p = nodes[i];
    nx[i] = p[0];
    ny[i] = p[1];
    nz[i] = p[2];
  }

  const outDeg = new Int32Array(n);
  const codes = new Uint8Array(m0);
  let m = 0;
  let minFactor = Infinity;

  for (let i = 0; i < m0; i++) {
    codes[i] = 255;
    const e = edges[i];
    if (!e[6]) continue;
    const kind = e[2];
    let code = 255;
    if (kind === 'walk') code = 0;
    else if (kind === 'stairs') code = 1;
    else if (kind === 'rope') code = 2;
    else if (kind === 'water') code = 3;
    else continue;
    const u = e[0];
    const v = e[1];
    const dx = nx[v] - nx[u];
    const dz = nz[v] - nz[u];
    if ((code === 0 || code === 3) && dx * dx + dz * dz === 0) continue;
    let factor;
    if (code === 0) factor = 1;
    else if (code === 1) factor = 1.6;
    else if (code === 2) factor = 3;
    else factor = 1 + e[5];
    codes[i] = code;
    outDeg[u]++;
    m++;
    if (factor < minFactor) minFactor = factor;
  }

  if (minFactor === Infinity) minFactor = 1;
  else if (!(minFactor > 0)) minFactor = 0;

  const off = new Int32Array(n + 1);
  for (let i = 0; i < n; i++) off[i + 1] = off[i] + outDeg[i];
  const cursor = off.slice(0, n);

  const srcA = new Int32Array(m);
  const toA = new Int32Array(m);
  const origA = new Int32Array(m);
  const kindA = new Uint8Array(m);
  const widthA = new Float64Array(m);
  const headA = new Float64Array(m);
  const upA = new Float64Array(m);
  const downA = new Float64Array(m);
  const depthA = new Float64Array(m);
  const timeA = new Float64Array(m);
  const climbA = new Float64Array(m);
  const rdeg = new Int32Array(n);

  for (let i = 0; i < m0; i++) {
    const code = codes[i];
    if (code === 255) continue;
    const e = edges[i];
    const u = e[0];
    const v = e[1];
    const pos = cursor[u]++;
    srcA[pos] = u;
    toA[pos] = v;
    origA[pos] = i;
    kindA[pos] = code;
    const w = e[3];
    const h = e[4];
    const dep = e[5];
    widthA[pos] = w;
    headA[pos] = h;
    depthA[pos] = dep;
    const dx = nx[v] - nx[u];
    const dy = ny[v] - ny[u];
    const dz = nz[v] - nz[u];
    const len = Math.sqrt(dx * dx + dy * dy + dz * dz);
    let factor;
    if (code === 0) factor = 1;
    else if (code === 1) factor = 1.6;
    else if (code === 2) factor = 3;
    else factor = 1 + dep;
    timeA[pos] = len * factor;
    climbA[pos] = dy > 0 ? 0.6 * dy : 0;
    if (code === 0 || code === 3) {
      const hz = Math.sqrt(dx * dx + dz * dz);
      if (dy > 0) {
        upA[pos] = dy / hz;
        downA[pos] = 0;
      } else if (dy < 0) {
        upA[pos] = 0;
        downA[pos] = -dy / hz;
      } else {
        upA[pos] = 0;
        downA[pos] = 0;
      }
    }
    rdeg[v]++;
  }

  const revOff = new Int32Array(n + 1);
  for (let i = 0; i < n; i++) revOff[i + 1] = revOff[i] + rdeg[i];
  const revCur = revOff.slice(0, n);
  const revEdge = new Int32Array(m);
  for (let e = 0; e < m; e++) {
    const v = toA[e];
    revEdge[revCur[v]++] = e;
  }

  const gF = new Float64Array(n);
  const gB = new Float64Array(n);
  const gFStamp = new Int32Array(n);
  const gBStamp = new Int32Array(n);
  const parF = new Int32Array(n);
  const parB = new Int32Array(n);
  const doneF = new Int32Array(n);
  const doneB = new Int32Array(n);
  const hFVal = new Float64Array(n);
  const hBVal = new Float64Array(n);
  const hFStamp = new Int32Array(n);
  const hBStamp = new Int32Array(n);
  const posF = new Int32Array(n);
  const posB = new Int32Array(n);
  posF.fill(-1);
  posB.fill(-1);
  const heapFNode = new Int32Array(n + 1);
  const heapFVal = new Float64Array(n + 1);
  const heapBNode = new Int32Array(n + 1);
  const heapBVal = new Float64Array(n + 1);

  function makeHeap(nodeArr, valArr, posArr, gArr) {
    let size = 0;

    function push(node, f) {
      let idx = posArr[node];
      if (idx < 0) {
        idx = ++size;
        nodeArr[idx] = node;
        valArr[idx] = f;
        posArr[node] = idx;
      } else {
        valArr[idx] = f;
      }
      const myG = gArr[node];
      while (idx > 1) {
        const par = idx >> 1;
        const pn = nodeArr[par];
        const pv = valArr[par];
        const pg = gArr[pn];
        let before = f < pv;
        if (f === pv) {
          if (myG > pg) before = true;
          else if (myG === pg && node < pn) before = true;
        }
        if (!before) break;
        nodeArr[idx] = pn;
        valArr[idx] = pv;
        posArr[pn] = idx;
        idx = par;
      }
      nodeArr[idx] = node;
      valArr[idx] = f;
      posArr[node] = idx;
    }

    function pop() {
      const top = nodeArr[1];
      posArr[top] = -1;
      const lastIdx = size;
      size--;
      if (lastIdx > 1) {
        const lastNode = nodeArr[lastIdx];
        const lastVal = valArr[lastIdx];
        const lastG = gArr[lastNode];
        let idx = 1;
        while (true) {
          let child = idx << 1;
          if (child > size) break;
          if (child + 1 <= size) {
            const n1 = nodeArr[child + 1];
            const n2 = nodeArr[child];
            const v1 = valArr[child + 1];
            const v2 = valArr[child];
            let second = v1 < v2;
            if (v1 === v2) {
              const g1 = gArr[n1];
              const g2 = gArr[n2];
              if (g1 > g2) second = true;
              else if (g1 === g2 && n1 < n2) second = true;
            }
            if (second) child++;
          }
          const cn = nodeArr[child];
          const cv = valArr[child];
          const cg = gArr[cn];
          let before = cv < lastVal;
          if (cv === lastVal) {
            if (cg > lastG) before = true;
            else if (cg === lastG && cn < lastNode) before = true;
          }
          if (!before) break;
          nodeArr[idx] = cn;
          valArr[idx] = cv;
          posArr[cn] = idx;
          idx = child;
        }
        nodeArr[idx] = lastNode;
        valArr[idx] = lastVal;
        posArr[lastNode] = idx;
      }
      return top;
    }

    function clear() {
      for (let i = 1; i <= size; i++) posArr[nodeArr[i]] = -1;
      size = 0;
    }

    function minKey() {
      return size > 0 ? valArr[1] : Infinity;
    }

    return { push, pop, clear, minKey };
  }

  const heapF = makeHeap(heapFNode, heapFVal, posF, gF);
  const heapB = makeHeap(heapBNode, heapBVal, posB, gB);

  let stamp = 0;

  function nextStamp() {
    stamp++;
    if (stamp > 2000000000) {
      gFStamp.fill(0);
      gBStamp.fill(0);
      hFStamp.fill(0);
      hBStamp.fill(0);
      doneF.fill(0);
      doneB.fill(0);
      stamp = 1;
    }
    return stamp;
  }

  function searchPath(startId, goalId, invSpeed, wLim, hLim, upLim, downLim, wadeLim, allRope) {
    const st = nextStamp();
    const scale = minFactor * invSpeed;
    const sx = nx[startId];
    const sy = ny[startId];
    const sz = nz[startId];
    const gx = nx[goalId];
    const gy = ny[goalId];
    const gz = nz[goalId];

    const dsx = gx - sx;
    const dsy = gy - sy;
    const dsz = gz - sz;
    let hStart = Math.sqrt(dsx * dsx + dsy * dsy + dsz * dsz) * scale;
    if (dsy > 0) hStart += 0.6 * dsy;

    gFStamp[startId] = st;
    gF[startId] = 0;
    parF[startId] = -1;
    hFStamp[startId] = st;
    hFVal[startId] = hStart;
    heapF.push(startId, hStart);

    gBStamp[goalId] = st;
    gB[goalId] = 0;
    parB[goalId] = -1;
    hBStamp[goalId] = st;
    hBVal[goalId] = hStart;
    heapB.push(goalId, hStart);

    let mu = Infinity;
    let meet = -1;

    while (true) {
      const fF = heapF.minKey();
      const fB = heapB.minKey();
      if (mu === Infinity) {
        if (fF === Infinity || fB === Infinity) break;
      } else if (fF >= mu || fB >= mu) {
        break;
      }

      if (fF <= fB) {
        const u = heapF.pop();
        doneF[u] = st;
        const gu = gF[u];
        const eEnd = off[u + 1];
        for (let ei = off[u]; ei < eEnd; ei++) {
          if (widthA[ei] < wLim || headA[ei] < hLim) continue;
          const k = kindA[ei];
          if (k === 0) {
            if (upA[ei] > upLim || downA[ei] > downLim) continue;
          } else if (k === 2) {
            if (!allRope) continue;
          } else if (k === 3) {
            if (upA[ei] > upLim || downA[ei] > downLim || depthA[ei] > wadeLim) continue;
          }
          const v = toA[ei];
          if (doneF[v] === st) continue;
          const ng = gu + timeA[ei] * invSpeed + climbA[ei];
          if (gFStamp[v] !== st) {
            gFStamp[v] = st;
            gF[v] = ng;
            parF[v] = ei;
          } else {
            if (!(ng < gF[v])) continue;
            gF[v] = ng;
            parF[v] = ei;
          }
          let hv;
          if (hFStamp[v] !== st) {
            const dx = gx - nx[v];
            const dy = gy - ny[v];
            const dz = gz - nz[v];
            hv = Math.sqrt(dx * dx + dy * dy + dz * dz) * scale;
            if (dy > 0) hv += 0.6 * dy;
            hFStamp[v] = st;
            hFVal[v] = hv;
          } else {
            hv = hFVal[v];
          }
          heapF.push(v, ng + hv);
          if (gBStamp[v] === st) {
            const cand = ng + gB[v];
            if (cand < mu) {
              mu = cand;
              meet = v;
            }
          }
        }
      } else {
        const v = heapB.pop();
        doneB[v] = st;
        const gv = gB[v];
        const rEnd = revOff[v + 1];
        for (let ri = revOff[v]; ri < rEnd; ri++) {
          const ei = revEdge[ri];
          if (widthA[ei] < wLim || headA[ei] < hLim) continue;
          const k = kindA[ei];
          if (k === 0) {
            if (upA[ei] > upLim || downA[ei] > downLim) continue;
          } else if (k === 2) {
            if (!allRope) continue;
          } else if (k === 3) {
            if (upA[ei] > upLim || downA[ei] > downLim || depthA[ei] > wadeLim) continue;
          }
          const u = srcA[ei];
          if (doneB[u] === st) continue;
          const ng = gv + timeA[ei] * invSpeed + climbA[ei];
          if (gBStamp[u] !== st) {
            gBStamp[u] = st;
            gB[u] = ng;
            parB[u] = ei;
          } else {
            if (!(ng < gB[u])) continue;
            gB[u] = ng;
            parB[u] = ei;
          }
          let hv;
          if (hBStamp[u] !== st) {
            const dx = nx[u] - sx;
            const dy = ny[u] - sy;
            const dz = nz[u] - sz;
            hv = Math.sqrt(dx * dx + dy * dy + dz * dz) * scale;
            if (dy > 0) hv += 0.6 * dy;
            hBStamp[u] = st;
            hBVal[u] = hv;
          } else {
            hv = hBVal[u];
          }
          heapB.push(u, ng + hv);
          if (gFStamp[u] === st) {
            const cand = ng + gF[u];
            if (cand < mu) {
              mu = cand;
              meet = u;
            }
          }
        }
      }
    }

    heapF.clear();
    heapB.clear();
    if (mu === Infinity) return null;

    const path = [];
    let x = meet;
    while (x !== startId) {
      const e = parF[x];
      path.push(e);
      x = srcA[e];
    }
    path.reverse();
    x = meet;
    while (x !== goalId) {
      const e = parB[x];
      path.push(e);
      x = toA[e];
    }
    return path;
  }

  function searchFinish(startId, goalId, invSpeed, count, wLim, hLim, upLim, downLim, wadeLim, allRope) {
    const kParty = count - 1;
    const initialPath = searchPath(startId, goalId, invSpeed, wLim, hLim, upLim, downLim, wadeLim, allRope);
    if (initialPath === null) return null;

    let initCost = 0;
    let initWeight = 0;
    for (let i = 0; i < initialPath.length; i++) {
      const ce = initialPath[i];
      const d = timeA[ce] * invSpeed + climbA[ce];
      initCost += d;
      const kind = kindA[ce];
      let w = 0;
      if (kind === 1 || kind === 2) w = d;
      else if (widthA[ce] < 3) w = 1;
      if (w > initWeight) initWeight = w;
    }

    let bestFinish = initCost + kParty * initWeight;
    const bestInitialPath = initialPath;
    let bestParent = -1;
    let bestEdge = -1;

    const scale = minFactor * invSpeed;
    const goalX = nx[goalId];
    const goalY = ny[goalId];
    const goalZ = nz[goalId];

    function geoBound(node) {
      const dx = goalX - nx[node];
      const dy = goalY - ny[node];
      const dz = goalZ - nz[node];
      let value = Math.sqrt(dx * dx + dy * dy + dz * dz) * scale;
      if (dy > 0) value += 0.6 * dy;
      return value;
    }

    let cap = 1024;
    let lblNode = new Int32Array(cap);
    let lblParent = new Int32Array(cap);
    let lblEdge = new Int32Array(cap);
    let lblCost = new Float64Array(cap);
    let lblWeight = new Float64Array(cap);
    let lblKey = new Float64Array(cap);
    let lblAlive = new Uint8Array(cap);
    let heap = new Int32Array(cap + 1);
    let labels = 0;
    let heapSize = 0;

    function growLabels() {
      const newCap = cap * 2;
      const nextNode = new Int32Array(newCap);
      const nextParent = new Int32Array(newCap);
      const nextEdge = new Int32Array(newCap);
      const nextCost = new Float64Array(newCap);
      const nextWeight = new Float64Array(newCap);
      const nextKey = new Float64Array(newCap);
      const nextAlive = new Uint8Array(newCap);
      nextNode.set(lblNode);
      nextParent.set(lblParent);
      nextEdge.set(lblEdge);
      nextCost.set(lblCost);
      nextWeight.set(lblWeight);
      nextKey.set(lblKey);
      nextAlive.set(lblAlive);
      const nextHeap = new Int32Array(newCap + 1);
      if (heapSize > 0) nextHeap.set(heap.subarray(1, heapSize + 1), 1);
      lblNode = nextNode;
      lblParent = nextParent;
      lblEdge = nextEdge;
      lblCost = nextCost;
      lblWeight = nextWeight;
      lblKey = nextKey;
      lblAlive = nextAlive;
      heap = nextHeap;
      cap = newCap;
    }

    function addLabel(node, parent, edge, cost, weight, key) {
      if (labels === cap) growLabels();
      const id = labels++;
      lblNode[id] = node;
      lblParent[id] = parent;
      lblEdge[id] = edge;
      lblCost[id] = cost;
      lblWeight[id] = weight;
      lblKey[id] = key;
      lblAlive[id] = 1;
      return id;
    }

    function labelLess(a, b) {
      const ka = lblKey[a];
      const kb = lblKey[b];
      if (ka < kb) return true;
      if (ka > kb) return false;
      const ga = lblCost[a] + kParty * lblWeight[a];
      const gb = lblCost[b] + kParty * lblWeight[b];
      if (ga > gb) return true;
      if (ga < gb) return false;
      return a < b;
    }

    function heapPush(id) {
      let idx = ++heapSize;
      heap[idx] = id;
      while (idx > 1) {
        const par = idx >> 1;
        if (labelLess(heap[idx], heap[par])) {
          const tmp = heap[idx];
          heap[idx] = heap[par];
          heap[par] = tmp;
          idx = par;
        } else break;
      }
    }

    function heapPop() {
      const top = heap[1];
      const last = heap[heapSize--];
      if (heapSize > 0) {
        heap[1] = last;
        let idx = 1;
        while (true) {
          let child = idx << 1;
          if (child > heapSize) break;
          if (child + 1 <= heapSize && labelLess(heap[child + 1], heap[child])) child++;
          if (labelLess(heap[child], heap[idx])) {
            const tmp = heap[idx];
            heap[idx] = heap[child];
            heap[child] = tmp;
            idx = child;
          } else break;
        }
      }
      return top;
    }

    const fronts = new Array(n);
    const rootId = addLabel(startId, -1, -1, 0, 0, geoBound(startId));
    fronts[startId] = [rootId];
    heapPush(rootId);

    while (true) {
      while (heapSize > 0 && lblAlive[heap[1]] === 0) heapPop();
      if (heapSize === 0) break;
      if (lblKey[heap[1]] >= bestFinish) break;
      const id = heapPop();
      if (lblAlive[id] === 0) continue;
      const u = lblNode[id];
      const curCost = lblCost[id];
      const curWeight = lblWeight[id];
      const eEnd = off[u + 1];
      for (let ei = off[u]; ei < eEnd; ei++) {
        if (widthA[ei] < wLim || headA[ei] < hLim) continue;
        const k = kindA[ei];
        if (k === 0) {
          if (upA[ei] > upLim || downA[ei] > downLim) continue;
        } else if (k === 2) {
          if (!allRope) continue;
        } else if (k === 3) {
          if (upA[ei] > upLim || downA[ei] > downLim || depthA[ei] > wadeLim) continue;
        }
        const d = timeA[ei] * invSpeed + climbA[ei];
        const nextCost = curCost + d;
        let w = 0;
        if (k === 1 || k === 2) w = d;
        else if (widthA[ei] < 3) w = 1;
        const nextWeight = w > curWeight ? w : curWeight;
        const v = toA[ei];
        if (v === goalId) {
          const candidate = nextCost + kParty * nextWeight;
          if (candidate < bestFinish) {
            bestFinish = candidate;
            bestParent = id;
            bestEdge = ei;
          }
          continue;
        }
        let list = fronts[v];
        if (!list) {
          list = [];
          fronts[v] = list;
        }
        let lo = 0;
        let hi = list.length;
        while (lo < hi) {
          const mid = (lo + hi) >> 1;
          if (lblWeight[list[mid]] < nextWeight) lo = mid + 1;
          else hi = mid;
        }
        if (lo > 0) {
          const prevId = list[lo - 1];
          if (lblCost[prevId] <= nextCost) continue;
        }
        if (lo < list.length) {
          const sameId = list[lo];
          if (lblWeight[sameId] === nextWeight && lblCost[sameId] <= nextCost) continue;
        }
        const key = nextCost + kParty * nextWeight + geoBound(v);
        if (key >= bestFinish) continue;
        let end = lo;
        while (end < list.length && lblCost[list[end]] >= nextCost) {
          lblAlive[list[end]] = 0;
          end++;
        }
        const newId = addLabel(v, id, ei, nextCost, nextWeight, key);
        if (end > lo) list.splice(lo, end - lo, newId);
        else list.splice(lo, 0, newId);
        heapPush(newId);
      }
    }

    if (bestParent < 0) return bestInitialPath;
    const path = [bestEdge];
    let cur = bestParent;
    while (cur >= 0) {
      const e = lblEdge[cur];
      if (e >= 0) path.push(e);
      cur = lblParent[cur];
    }
    path.reverse();
    return path;
  }

  function buildResult(path, invSpeed, count) {
    const len = path.length;
    const outEdges = new Array(len);
    const steps = new Array(len);
    const regroup = [];
    const prevExit = new Array(count).fill(0);
    let total = 0;

    for (let i = 0; i < len; i++) {
      const ce = path[i];
      outEdges[i] = origA[ce];
      const k = kindA[ce];
      const dur = timeA[ce] * invSpeed + climbA[ce];
      total += dur;
      const isStairsRope = k === 1 || k === 2;
      const isLine = isStairsRope || widthA[ce] < 3;
      const mode = isLine ? 'line' : 'open';
      const slots = new Array(count);
      for (let p = 0; p < count; p++) {
        let t = prevExit[p];
        if (isLine && p > 0) {
          const prev = slots[p - 1];
          if (isStairsRope) {
            if (prev[1] > t) t = prev[1];
          } else {
            const bound = prev[0] + 1;
            if (bound > t) t = bound;
          }
        }
        const out = t + dur;
        slots[p] = [t, out];
        prevExit[p] = out;
      }
      steps[i] = { mode, slots };
      if (!isLine && i > 0 && steps[i - 1].mode === 'line') regroup.push(i);
    }

    const finish = len > 0 ? steps[len - 1].slots[count - 1][1] : 0;
    return { edges: outEdges, cost: total, steps, finish, regroup };
  }

  const cache = new Map();
  let cachedEdges = 0;

  function cachePut(key, value, edgeCount) {
    while (cache.size >= CACHE_MAX || (edgeCount > 0 && cachedEdges + edgeCount > CACHE_EDGES_MAX)) {
      if (cache.size === 0) break;
      const first = cache.keys().next().value;
      const old = cache.get(first);
      cache.delete(first);
      if (old !== null) cachedEdges -= old.length;
    }
    cache.set(key, value);
    cachedEdges += edgeCount;
  }

  function plan(query) {
    const startId = query.start;
    const goalId = query.goal;
    if (startId === goalId) {
      return { edges: [], cost: 0, steps: [], finish: 0, regroup: [] };
    }

    const party = query.party;
    const count = party.length;
    let maxWidth = -Infinity;
    let maxHeight = -Infinity;
    let minUp = Infinity;
    let minDown = Infinity;
    let minWade = Infinity;
    let minSpeed = Infinity;
    let allRope = true;

    for (let i = 0; i < count; i++) {
      const p = party[i];
      if (p.width > maxWidth) maxWidth = p.width;
      if (p.height > maxHeight) maxHeight = p.height;
      if (p.up < minUp) minUp = p.up;
      if (p.down < minDown) minDown = p.down;
      if (p.wade < minWade) minWade = p.wade;
      if (p.speed < minSpeed) minSpeed = p.speed;
      if (!p.rope) allRope = false;
    }

    const invSpeed = 1 / minSpeed;
    const baseKey = maxWidth + '|' + maxHeight + '|' + minUp + '|' + minDown + '|' + minWade + '|' +
      (allRope ? '1' : '0') + '|' + minSpeed + '|' + startId + '|' + goalId;
    const finishMode = query.objective === 'finish' && count > 1;
    const key = (finishMode ? 'f|' + count + '|' : 'c|') + baseKey;

    if (cache.has(key)) {
      const held = cache.get(key);
      cache.delete(key);
      cache.set(key, held);
      if (held === null) return null;
      return buildResult(held, invSpeed, count);
    }

    const wLim = maxWidth - TOL;
    const hLim = maxHeight - TOL;
    const upLim = minUp + TOL;
    const downLim = minDown + TOL;
    const wadeLim = minWade + TOL;

    const path = finishMode
      ? searchFinish(startId, goalId, invSpeed, count, wLim, hLim, upLim, downLim, wadeLim, allRope)
      : searchPath(startId, goalId, invSpeed, wLim, hLim, upLim, downLim, wadeLim, allRope);
    if (path === null) {
      cachePut(key, null, 0);
      return null;
    }
    const packed = Int32Array.from(path);
    const result = buildResult(packed, invSpeed, count);
    cachePut(key, packed, packed.length);
    return result;
  }

  return { plan };
}
