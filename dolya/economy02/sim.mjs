const FAM_SHARE = [0.2, 0.2, 0.2, 0.2, 0.2];
const SLOT_W = [0.07, 0.05, 0.08, 0.04, 0.06, 0.09, 0.03, 0.07, 0.05, 0.06, 0.04, 0.08, 0.07, 0.05, 0.09, 0.07];
const ZONE_COST = [12, 22, 40, 70];
const ZONE_RISK = [0.02, 0.05, 0.10, 0.18];
const ZONE_TIME = [1, 2, 2, 3];
const LOCAL_NORM = 0.2;
const SCOUT_FEE = 10;
const SCOUT_THRESHOLD = 15;
const CAND_SAMPLE = 4;
const UNKNOWN_PROBES = 8;
const P_START = 1;
const P_LOSS = 2;
const P_SCOUT_NOISE = 3;
const P_SCOUT_PICK = 4;
const P_SAMPLE = 5;

const hash01 = (seed, step, agent, purpose, extra) => {
  let x = (seed | 0) ^ Math.imul(step | 0, 0x9e3779b1) ^ Math.imul(agent | 0, 0x85ebca6b) ^
    Math.imul(purpose | 0, 0xc2b2ae35) ^ Math.imul(extra | 0, 0x27d4eb2f);
  x ^= x >>> 16;
  x = Math.imul(x, 0x7feb352d);
  x ^= x >>> 15;
  x = Math.imul(x, 0x846ca68b);
  x ^= x >>> 16;
  return (x >>> 0) / 4294967296;
};

const clamp01 = (v) => (v < 0 ? 0 : (v > 1 ? 1 : v));
const round9 = (v) => Math.round(v * 1e9) / 1e9;

export const growStock = (stock, cap, growth) => {
  const room = cap - stock;
  if (!(room > 0) || !(growth > 0)) return { stock, added: 0 };
  const added = growth < room ? growth : room;
  return { stock: stock + added, added };
};

export const tripCost = (zone, famTrips, skill) => {
  const factor = skill ? (1 - Math.min(0.30, 0.03 * famTrips)) : 1;
  return ZONE_COST[zone] * factor;
};

export const matchExact = (lots, demand, isLocal) => {
  let total = 0;
  const n = demand.length;
  for (let g = 0; g < n; g++) {
    const D = demand[g];
    if (!(D > 1e-15)) continue;
    let sum = 0;
    for (let i = 0; i < lots.length; i++) {
      const L = lots[i];
      if (L.good === g && L.qty > 1e-15) sum += L.qty;
    }
    if (!(sum > 1e-15)) continue;
    const ratio = D < sum ? D / sum : 1;
    let soldHere = 0;
    for (let i = 0; i < lots.length; i++) {
      const L = lots[i];
      if (L.good !== g || !(L.qty > 1e-15)) continue;
      const take = ratio === 1 ? L.qty : L.qty * ratio;
      if (!(take > 0)) continue;
      if (ratio === 1) L.qty = 0;
      else {
        L.qty -= take;
        if (L.qty < 1e-15) L.qty = 0;
      }
      if (isLocal) {
        L.soldLocal = (L.soldLocal || 0) + take;
        L.revLocal = (L.revLocal || 0) + take * L.price;
      } else {
        L.soldCity = (L.soldCity || 0) + take;
        L.revCity = (L.revCity || 0) + take * L.price;
      }
      soldHere += take;
    }
    total += soldHere;
  }
  return total;
};

export const matchFamily = (lots, pool, isLocal) => {
  let total = 0;
  const fams = pool.length;
  for (let f = 0; f < fams; f++) {
    const D = pool[f];
    if (!(D > 1e-15)) continue;
    let sum = 0;
    for (let i = 0; i < lots.length; i++) {
      const L = lots[i];
      if (L.f === f && L.qty > 1e-15) sum += L.qty;
    }
    if (!(sum > 1e-15)) continue;
    const ratio = D < sum ? D / sum : 1;
    let soldHere = 0;
    for (let i = 0; i < lots.length; i++) {
      const L = lots[i];
      if (L.f !== f || !(L.qty > 1e-15)) continue;
      const take = ratio === 1 ? L.qty : L.qty * ratio;
      if (!(take > 0)) continue;
      if (ratio === 1) L.qty = 0;
      else {
        L.qty -= take;
        if (L.qty < 1e-15) L.qty = 0;
      }
      if (isLocal) {
        L.soldLocal = (L.soldLocal || 0) + take;
        L.revLocal = (L.revLocal || 0) + take * L.price;
      } else {
        L.soldCity = (L.soldCity || 0) + take;
        L.revCity = (L.revCity || 0) + take * L.price;
      }
      soldHere += take;
    }
    total += soldHere;
  }
  return total;
};

export const run = (o, world, observe = null) => {
  const opts = o || {};
  const teams = opts.teams === undefined ? 50 : Math.max(0, Math.floor(opts.teams));
  const years = opts.years === undefined ? 10 : Math.max(0, +opts.years);
  const steps = Math.max(1, Math.round(years * 24));
  const localOn = (opts.local === undefined ? 1 : opts.local) ? 1 : 0;
  const skillOn = (opts.skill === undefined ? 1 : opts.skill) ? 1 : 0;
  const subRaw = opts.sub === undefined ? 0.35 : +opts.sub;
  const sub = clamp01(subRaw);
  const familyOnly = sub >= 1 - 1e-12;
  const policy = opts.policy || 'free';
  const seed = (opts.seed === undefined ? 1847 : opts.seed) | 0;

  const siteList = (world && world.sites) ? world.sites : [];
  const S = siteList.length;
  const rawOrders0 = (world && world.orders) ? world.orders : [];
  const k = rawOrders0.length;
  const nPerFam = Math.max(1, Math.round(k / 5));

  const fam = new Int32Array(S);
  const zone = new Int32Array(S);
  const good = new Int32Array(S);
  const growth = new Float64Array(S);
  const cap = new Float64Array(S);
  const price = new Float64Array(S);
  const stock = new Float64Array(S);
  const repl = new Float64Array(S);
  const extrSite = new Float64Array(S);
  const reqBySite = new Float64Array(S);
  const takenBySite = new Float64Array(S);
  const ratioBySite = new Float64Array(S);
  for (let s = 0; s < S; s++) {
    const st = siteList[s];
    fam[s] = st.f | 0;
    zone[s] = st.zone | 0;
    good[s] = st.good | 0;
    growth[s] = +st.growth || 0;
    cap[s] = +st.cap || 0;
    price[s] = +st.price || 0;
    stock[s] = cap[s] > 0 ? cap[s] : 0;
  }
  let minStock = S > 0 ? 1e300 : 0;
  for (let s = 0; s < S; s++) if (stock[s] < minStock) minStock = stock[s];

  let startSite = -1;
  for (let s = 0; s < S; s++) {
    if (fam[s] === 0 && zone[s] === 0) { startSite = s; break; }
  }
  if (startSite < 0 && S > 0) startSite = 0;
  const startFam = startSite >= 0 ? fam[startSite] : 0;

  const initKnown = [];
  for (let f = 0; f < 5; f++) {
    for (let z = 0; z < 4; z++) {
      let found = -1;
      for (let s = 0; s < S; s++) {
        if (fam[s] === f && zone[s] === z) { found = s; break; }
      }
      if (found >= 0) initKnown.push(found);
    }
  }
  if (startSite >= 0 && initKnown.indexOf(startSite) < 0) initKnown.push(startSite);

  const N = teams;
  const knownLists = new Array(N);
  const knownFlag = new Uint8Array(N * S);
  const est = new Float64Array(N * S);
  const estStep = new Int32Array(N * S);
  const favSite = new Int32Array(N);
  const startOfAgent = new Int32Array(N);
  for (let a = 0; a < N; a++) {
    let base = initKnown.slice();
    let s0 = startSite;
    if (a > 0 && S > 0) {
      s0 = Math.floor(hash01(seed, 0, a, P_START, 0) * S);
      if (s0 >= S) s0 = S - 1;
      if (s0 < 0) s0 = 0;
      if (base.indexOf(s0) < 0) base.push(s0);
    }
    startOfAgent[a] = s0;
    let list = base;
    if (a === 0 && S > 0) {
      if (policy === 'repeat') list = [startSite];
      else if (policy === 'upper') list = base.filter((s) => zone[s] <= 1);
      else if (policy === 'family') list = base.filter((s) => fam[s] === startFam);
    }
    if (list.length === 0 && S > 0) list = [startSite >= 0 ? startSite : 0];
    knownLists[a] = list;
    let fav = s0;
    if (a === 0) fav = list.indexOf(startSite) >= 0 ? startSite : list[0];
    if (fav === undefined) fav = -1;
    favSite[a] = fav;
    for (let j = 0; j < list.length; j++) {
      const s = list[j];
      if (s < 0 || s >= S) continue;
      const idx = a * S + s;
      knownFlag[idx] = 1;
      est[idx] = cap[s];
      estStep[idx] = 0;
    }
  }

  const goodFam = new Int32Array(k);
  for (let g = 0; g < k; g++) {
    let f = Math.floor(g / nPerFam);
    if (f > 4) f = 4;
    if (f < 0) f = 0;
    goodFam[g] = f;
  }
  const localWeight = new Float64Array(nPerFam);
  let sumW = 0;
  for (let r = 0; r < nPerFam; r++) {
    let w = 0;
    for (let ss = r; ss < 16; ss += nPerFam) w += SLOT_W[ss];
    localWeight[r] = w;
    sumW += w;
  }
  if (sumW <= 0) {
    for (let r = 0; r < nPerFam; r++) localWeight[r] = 1 / nPerFam;
  } else {
    for (let r = 0; r < nPerFam; r++) localWeight[r] /= sumW;
  }
  const goodWeight = new Float64Array(k);
  for (let g = 0; g < k; g++) {
    const f = goodFam[g];
    const r = g - f * nPerFam;
    goodWeight[g] = (r >= 0 && r < nPerFam) ? localWeight[r] : 0;
  }

  const cityFamStatic = new Float64Array(5);
  let rawSumStatic = 0;
  for (let g = 0; g < k; g++) {
    const v = +rawOrders0[g] || 0;
    rawSumStatic += v;
    cityFamStatic[goodFam[g]] += v;
  }
  for (let f = 0; f < 5; f++) cityFamStatic[f] = round9(cityFamStatic[f]);
  let famSumStatic = 0;
  for (let f = 0; f < 5; f++) famSumStatic += cityFamStatic[f];
  const exactCityStatic = new Float64Array(k);
  const poolCityStatic = new Float64Array(5);
  let cityPresentedStatic = 0;
  if (familyOnly) {
    for (let f = 0; f < 5; f++) poolCityStatic[f] = sub * cityFamStatic[f];
    cityPresentedStatic = famSumStatic;
  } else {
    for (let g = 0; g < k; g++) exactCityStatic[g] = (1 - sub) * (+rawOrders0[g] || 0);
    for (let f = 0; f < 5; f++) poolCityStatic[f] = sub * cityFamStatic[f];
    cityPresentedStatic = (1 - sub) * rawSumStatic + sub * famSumStatic;
  }
  const orderSeries = Array.isArray(world && world.orderSeries) ? world.orderSeries : null;
  const seriesFam = new Float64Array(5);
  const seriesExact = new Float64Array(k);
  const seriesPool = new Float64Array(5);

  const localExact = new Float64Array(k);
  const localPool = new Float64Array(5);
  const famLocal = new Float64Array(5);
  const sigFamPrev = new Float64Array(5);
  const sigFamCur = new Float64Array(5);
  for (let f = 0; f < 5; f++) sigFamPrev[f] = 0.5;
  const sigGoodPrev = new Float64Array(k);
  const sigGoodCur = new Float64Array(k);
  if (!familyOnly) {
    for (let g = 0; g < k; g++) sigGoodPrev[g] = 0.5;
  }
  const offeredFam = new Float64Array(5);
  const soldFam = new Float64Array(5);
  const offeredGood = new Float64Array(k);
  const soldGood = new Float64Array(k);

  const busyType = new Int8Array(N);
  const arrival = new Int32Array(N);
  const tripSite = new Int32Array(N);
  const tripZone = new Int32Array(N);
  const scoutTarget = new Int32Array(N);
  for (let a = 0; a < N; a++) scoutTarget[a] = -1;
  const idleStreak = new Int32Array(N);
  const lastSiteAgent = new Int32Array(N);
  const lastFamAgent = new Int32Array(N);
  for (let a = 0; a < N; a++) { lastSiteAgent[a] = -1; lastFamAgent[a] = -1; }
  const famTripCount = new Int32Array(N * 5);
  const agentProfit = new Float64Array(N);
  const agentLate = new Float64Array(N);
  const agentYearProfit = new Float64Array(N);
  const agentActiveTrips = new Int32Array(N);
  const stepProfit = new Float64Array(N);
  const topSiteCount = new Int32Array(S);

  const lateWindow = 5 * 24;
  const yearWindow = 24;
  const lateStart = Math.max(0, steps - lateWindow);
  const activeStart = Math.max(0, steps - yearWindow);

  let tripsTotal = 0;
  let shortTotal = 0;
  let unsoldTotal = 0;
  let failedTotal = 0;
  let deepTotal = 0;
  let switchesTotal = 0;
  let familySwitchesTotal = 0;
  let scoutsTotal = 0;
  let requestedTotal = 0;
  let extractedTotal = 0;
  let lostTotal = 0;
  let soldTotal = 0;
  let discardedTotal = 0;
  let ordersTotal = 0;
  let localOrdersTotal = 0;
  let localSoldTotal = 0;
  let costsTotal = 0;
  let revenueTotal = 0;

  let captainTrips = 0;
  let captainDeep = 0;
  let captainScouts = 0;
  let captainSwitches = 0;

  let prevComp = new Int32Array(N);
  let currComp = new Int32Array(N);
  let prevAgents = [];
  let prevTotal = 0;

  const siteAllowed = (a, s) => {
    if (a !== 0) return true;
    if (policy === 'repeat') return s === startSite;
    if (policy === 'upper') return zone[s] <= 1;
    if (policy === 'family') return fam[s] === startFam;
    return true;
  };

  for (let t = 0; t < steps; t++) {
    for (let s = 0; s < S; s++) {
      const room = cap[s] - stock[s];
      if (room > 0 && growth[s] > 0) {
        const add = growth[s] < room ? growth[s] : room;
        stock[s] += add;
        repl[s] += add;
      }
    }

    const compAgents = [];
    const completedAgents = [];
    const touchedSites = [];
    for (let a = 0; a < N; a++) {
      const bt = busyType[a];
      if (bt === 0 || arrival[a] !== t) continue;
      if (bt === 2) {
        busyType[a] = 0;
        costsTotal += SCOUT_FEE;
        stepProfit[a] -= SCOUT_FEE;
        scoutsTotal++;
        if (a === 0) captainScouts++;
        const s = scoutTarget[a];
        scoutTarget[a] = -1;
        if (s >= 0 && s < S) {
          const idx = a * S + s;
          if (!knownFlag[idx]) {
            knownFlag[idx] = 1;
            knownLists[a].push(s);
            const factor = 0.4 + 1.2 * hash01(seed, t, a, P_SCOUT_NOISE, s);
            let e = stock[s] * factor;
            if (e > cap[s]) e = cap[s];
            if (e < 0) e = 0;
            est[idx] = e;
            estStep[idx] = t;
            favSite[a] = s;
          }
        }
      } else {
        busyType[a] = 0;
        compAgents.push(a);
        const s = tripSite[a];
        if (reqBySite[s] === 0) touchedSites.push(s);
        reqBySite[s] += 1;
      }
    }

    for (let ti = 0; ti < touchedSites.length; ti++) {
      const s = touchedSites[ti];
      const req = reqBySite[s];
      const avail = stock[s];
      let ratio = 0;
      if (req > 0 && avail > 0) ratio = avail >= req ? 1 : avail / req;
      ratioBySite[s] = ratio;
      takenBySite[s] = 0;
    }

    const lots = [];
    for (let ci = 0; ci < compAgents.length; ci++) {
      const a = compAgents[ci];
      const s = tripSite[a];
      const z = tripZone[a];
      const f = fam[s];
      const g = good[s];
      const take = ratioBySite[s];
      takenBySite[s] += take;
      extractedTotal += take;
      extrSite[s] += take;
      if (take < 1 - 1e-9) shortTotal++;
      tripsTotal++;
      requestedTotal += 1;
      if (z >= 2) {
        deepTotal++;
        if (a === 0) captainDeep++;
      }
      if (a === 0) captainTrips++;
      if (lastSiteAgent[a] >= 0) {
        if (lastSiteAgent[a] !== s) {
          switchesTotal++;
          if (a === 0) captainSwitches++;
        }
        if (lastFamAgent[a] !== f) familySwitchesTotal++;
      }
      lastSiteAgent[a] = s;
      lastFamAgent[a] = f;
      topSiteCount[s]++;
      const risk = ZONE_RISK[z];
      const lost = take * risk * hash01(seed, t, a, P_LOSS, s);
      lostTotal += lost;
      const offered = take - lost;
      const famCnt = famTripCount[a * 5 + f];
      const cost = tripCost(z, famCnt, skillOn);
      famTripCount[a * 5 + f] = famCnt + 1;
      costsTotal += cost;
      stepProfit[a] -= cost;
      const eidx = a * S + s;
      let oldE = est[eidx];
      const dt = t - estStep[eidx];
      if (dt > 0) {
        oldE += growth[s] * dt;
        if (oldE > cap[s]) oldE = cap[s];
        if (oldE < 0) oldE = 0;
      }
      if (take < 1 - 1e-9) est[eidx] = 0;
      else {
        let ne = oldE - take;
        if (ne < 0) ne = 0;
        est[eidx] = ne;
      }
      estStep[eidx] = t;
      lots.push({
        agent: a, site: s, f, good: g, price: price[s],
        qty: offered, offered, cost, soldCity: 0, revCity: 0,
        soldLocal: 0, revLocal: 0, revenue: 0,
      });
      completedAgents.push(a);
      currComp[a] += 1;
    }

    for (let ti = 0; ti < touchedSites.length; ti++) {
      const s = touchedSites[ti];
      const taken = takenBySite[s];
      stock[s] -= taken;
      if (stock[s] < 0) stock[s] = 0;
      if (stock[s] < minStock) minStock = stock[s];
      reqBySite[s] = 0;
    }

    let curExact = exactCityStatic;
    let curPool = poolCityStatic;
    let curPresented = cityPresentedStatic;
    if (orderSeries) {
      const ord = (orderSeries[t] && orderSeries[t].length === k) ? orderSeries[t] : rawOrders0;
      seriesFam.fill(0);
      let rawSum = 0;
      for (let g = 0; g < k; g++) {
        const v = +ord[g] || 0;
        rawSum += v;
        seriesFam[goodFam[g]] += v;
      }
      for (let f = 0; f < 5; f++) seriesFam[f] = round9(seriesFam[f]);
      let famSum = 0;
      for (let f = 0; f < 5; f++) famSum += seriesFam[f];
      if (familyOnly) {
        for (let f = 0; f < 5; f++) seriesPool[f] = sub * seriesFam[f];
        curPresented = famSum;
      } else {
        for (let g = 0; g < k; g++) seriesExact[g] = (1 - sub) * (+ord[g] || 0);
        for (let f = 0; f < 5; f++) seriesPool[f] = sub * seriesFam[f];
        curPresented = (1 - sub) * rawSum + sub * famSum;
      }
      curExact = seriesExact;
      curPool = seriesPool;
    }

    const localActive = localOn === 1 && prevTotal > 0 && k > 0;
    let localOrdersAdd = 0;
    if (localActive) {
      localOrdersAdd = LOCAL_NORM * prevTotal;
      for (let f = 0; f < 5; f++) famLocal[f] = localOrdersAdd * FAM_SHARE[f];
    }
    ordersTotal += curPresented + (localActive ? localOrdersAdd : 0);
    if (localActive) localOrdersTotal += localOrdersAdd;

    if (lots.length > 0) {
      if (!familyOnly) matchExact(lots, curExact, false);
      if (sub > 1e-15) matchFamily(lots, curPool, false);
    }
    if (localActive && lots.length > 0) {
      if (!familyOnly) {
        for (let g = 0; g < k; g++) {
          const f = goodFam[g];
          localExact[g] = (1 - sub) * famLocal[f] * goodWeight[g];
        }
        matchExact(lots, localExact, true);
        if (sub > 1e-15) {
          for (let f = 0; f < 5; f++) localPool[f] = sub * famLocal[f];
          matchFamily(lots, localPool, true);
        }
      } else {
        for (let f = 0; f < 5; f++) localPool[f] = sub * famLocal[f];
        matchFamily(lots, localPool, true);
      }
    }

    offeredFam.fill(0);
    soldFam.fill(0);
    if (!familyOnly) {
      offeredGood.fill(0);
      soldGood.fill(0);
    }
    let localRevenue = 0;
    let localUnits = 0;
    for (let li = 0; li < lots.length; li++) {
      const L = lots[li];
      const revC = L.revCity;
      const revL = L.revLocal;
      const totRev = revC + revL;
      L.revenue = totRev;
      revenueTotal += totRev;
      stepProfit[L.agent] += totRev;
      soldTotal += L.soldCity + L.soldLocal;
      localUnits += L.soldLocal;
      localRevenue += revL;
      offeredFam[L.f] += L.offered;
      soldFam[L.f] += L.soldCity;
      if (!familyOnly) {
        offeredGood[L.good] += L.offered;
        soldGood[L.good] += L.soldCity;
      }
      let left = L.offered - L.soldCity - L.soldLocal;
      if (left < 0) left = 0;
      if (left > 0) {
        discardedTotal += left;
        if (left > 1e-9) unsoldTotal++;
      }
      if (totRev < L.cost) failedTotal++;
    }
    if (observe) observe(t, lots.map(({site, offered, revLocal}) => ({site, offered, revLocal})));
    localSoldTotal += localUnits;
    for (let f = 0; f < 5; f++) {
      const off = offeredFam[f];
      sigFamCur[f] = off > 1e-9 ? clamp01(soldFam[f] / off) : 0.5;
    }
    if (!familyOnly) {
      for (let g = 0; g < k; g++) {
        const off = offeredGood[g];
        sigGoodCur[g] = off > 1e-9 ? clamp01(soldGood[g] / off) : 0.5;
      }
    }
    if (localActive && localRevenue > 0 && prevAgents.length > 0) {
      let alloc = 0;
      const cnt = prevAgents.length;
      for (let i = 0; i < cnt; i++) {
        const a = prevAgents[i];
        let share;
        if (i === cnt - 1) share = localRevenue - alloc;
        else share = localRevenue * (prevComp[a] / prevTotal);
        alloc += share;
        costsTotal += share;
        stepProfit[a] -= share;
      }
    }

    for (let a = 0; a < N; a++) {
      if (busyType[a] !== 0) continue;
      const klist = knownLists[a];
      const kl = klist.length;
      let bestScore = -1e300;
      let bestSite = -1;
      if (kl > 0) {
        const cands = [];
        if (kl <= CAND_SAMPLE) {
          for (let i = 0; i < kl; i++) cands.push(klist[i]);
        } else {
          const fav = favSite[a];
          if (fav >= 0 && fav < S && knownFlag[a * S + fav]) cands.push(fav);
          for (let j = 0; j < CAND_SAMPLE; j++) {
            let pos = Math.floor(hash01(seed, t, a, P_SAMPLE, j) * kl);
            if (pos >= kl) pos = kl - 1;
            if (pos < 0) pos = 0;
            const s = klist[pos];
            if (cands.indexOf(s) < 0) cands.push(s);
          }
        }
        for (let ci = 0; ci < cands.length; ci++) {
          const s = cands[ci];
          if (!siteAllowed(a, s)) continue;
          const z = zone[s];
          const dur = ZONE_TIME[z];
          if (t + dur >= steps) continue;
          const f = fam[s];
          const eidx = a * S + s;
          let e = est[eidx];
          const dt = t - estStep[eidx];
          if (dt > 0) {
            e += growth[s] * dt;
            if (e > cap[s]) e = cap[s];
            if (e < 0) e = 0;
            est[eidx] = e;
            estStep[eidx] = t;
          }
          if (!(e > 1e-12)) continue;
          const take1 = e < 1 ? e : 1;
          const fsig = sigFamPrev[f];
          let mix = fsig;
          if (!familyOnly) mix = 0.5 * (fsig + sigGoodPrev[good[s]]);
          let prob = 0.35 + 0.60 * mix;
          if (prob < 0.20) prob = 0.20;
          if (prob > 0.99) prob = 0.99;
          const surv = 1 - ZONE_RISK[z] * 0.5;
          const cost = tripCost(z, famTripCount[a * 5 + f], skillOn);
          const score = (take1 * surv * prob * price[s] - cost) / dur;
          if (score > bestScore) {
            bestScore = score;
            bestSite = s;
          }
        }
      }
      let scoutAllowed = true;
      if (a === 0 && (policy === 'repeat' || policy === 'noScout')) scoutAllowed = false;
      let target = -1;
      if (scoutAllowed && t + 1 < steps && bestScore < SCOUT_THRESHOLD && S > 0) {
        for (let j = 0; j < UNKNOWN_PROBES; j++) {
          let idx = Math.floor(hash01(seed, t, a, P_SCOUT_PICK, j) * S);
          if (idx >= S) idx = S - 1;
          if (idx < 0) idx = 0;
          if (knownFlag[a * S + idx]) continue;
          if (a === 0) {
            if (policy === 'upper' && zone[idx] > 1) continue;
            if (policy === 'family' && fam[idx] !== startFam) continue;
          }
          target = idx;
          break;
        }
      }
      if (target >= 0) {
        busyType[a] = 2;
        arrival[a] = t + 1;
        scoutTarget[a] = target;
        idleStreak[a] = 0;
      } else {
        const minScore = idleStreak[a] >= 2 ? 0.0 : 0.25;
        if (bestSite >= 0 && bestScore > minScore) {
          const d = ZONE_TIME[zone[bestSite]];
          busyType[a] = 1;
          arrival[a] = t + d;
          tripSite[a] = bestSite;
          tripZone[a] = zone[bestSite];
          idleStreak[a] = 0;
          favSite[a] = bestSite;
        } else {
          idleStreak[a]++;
          if (idleStreak[a] > 8) idleStreak[a] = 8;
        }
      }
    }

    for (let a = 0; a < N; a++) {
      const sp = stepProfit[a];
      if (sp !== 0) {
        agentProfit[a] += sp;
        if (t >= lateStart) agentLate[a] += sp;
        if (t >= activeStart) agentYearProfit[a] += sp;
        stepProfit[a] = 0;
      }
    }
    if (t >= activeStart) {
      for (let ci = 0; ci < completedAgents.length; ci++) {
        agentActiveTrips[completedAgents[ci]]++;
      }
    }

    for (let i = 0; i < prevAgents.length; i++) prevComp[prevAgents[i]] = 0;
    const tmpComp = prevComp;
    prevComp = currComp;
    currComp = tmpComp;
    prevAgents = completedAgents;
    prevTotal = completedAgents.length;

    for (let f = 0; f < 5; f++) sigFamPrev[f] = sigFamCur[f];
    if (!familyOnly) {
      for (let g = 0; g < k; g++) sigGoodPrev[g] = sigGoodCur[g];
    }
  }

  let sumAgentProfit = 0;
  for (let a = 0; a < N; a++) sumAgentProfit += agentProfit[a];
  let lateProfit = 0;
  for (let a = 0; a < N; a++) lateProfit += agentLate[a];

  let stockError = 0;
  for (let s = 0; s < S; s++) {
    const err = Math.abs((cap[s] > 0 ? cap[s] : 0) + repl[s] - extrSite[s] - stock[s]);
    if (err > stockError) stockError = err;
  }
  const profit = revenueTotal - costsTotal;
  const cashError = Math.abs(sumAgentProfit - profit);
  let maxSiteTrips = 0;
  for (let s = 0; s < S; s++) if (topSiteCount[s] > maxSiteTrips) maxSiteTrips = topSiteCount[s];
  const topShare = tripsTotal > 0 ? maxSiteTrips / tripsTotal : 0;
  let active = 0;
  let viable = 0;
  for (let a = 0; a < N; a++) {
    if (agentActiveTrips[a] > 0) {
      active++;
      if (agentYearProfit[a] > 0) viable++;
    }
  }

  return {
    trips: tripsTotal,
    short: shortTotal,
    unsold: unsoldTotal,
    failed: failedTotal,
    deep: deepTotal,
    switches: switchesTotal,
    familySwitches: familySwitchesTotal,
    scouts: scoutsTotal,
    requested: requestedTotal,
    extracted: extractedTotal,
    lost: lostTotal,
    sold: soldTotal,
    discarded: discardedTotal,
    orders: ordersTotal,
    localOrders: localOrdersTotal,
    localSold: localSoldTotal,
    profit,
    costs: costsTotal,
    revenue: revenueTotal,
    stockError,
    cashError,
    minStock: S > 0 ? minStock : 0,
    active,
    viable,
    topShare,
    captainProfit: N > 0 ? agentProfit[0] : 0,
    captainTrips,
    captainDeep,
    captainScouts,
    captainSwitches,
    captainLate: N > 0 ? agentLate[0] : 0,
    lateProfit,
  };
};
