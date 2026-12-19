// Экономика Устья, опыт 03. Месяц — шаг, деньги — медяки.
// Модель без внешних ресурсов: всё состояние строится из o и world.

const TRAVEL_BASE = 10;
const TRAVEL_ZONE = 5;
const FIELD_BASE = 0.04;
const FIELD_ZONE = 0.025;
const FIELD_VAR = 0.08;
const STORE_CAP = 2;
const SPOIL = 0.05;
const RENT_RATE = 3;
const MASTER_SHARE = 0.5;
const PREMIUM = 1.15;
const EXPORT_RESALE = 1.05;
const EXPORT_TRANSPORT = 12;
const EXPORT_CAP = 18;
const EXPORT_BUDGET = 1800;
const INIT_CLEAR = 0.45;
const EPS = 1e-10;

const RECIPES = [
  { f0: 0, f1: 1, n0: 2, n1: 1, work: 95, cap: 6 },
  { f0: 2, f1: 3, n0: 1, n1: 2, work: 115, cap: 4 }
];

const clamp = (x, a, b) => (x < a ? a : (x > b ? b : x));
const num = (v, d) => (typeof v === 'number' && Number.isFinite(v) ? v : d);
const clean = (x) => (Number.isFinite(x) ? x : 0);

const mix32 = (x) => {
  x = Math.imul(x ^ (x >>> 16), 0x7feb352d) >>> 0;
  x = Math.imul(x ^ (x >>> 15), 0x846ca68b) >>> 0;
  return (x ^ (x >>> 16)) >>> 0;
};

// Парная случайность: зёрно, агент, участок, месяц, назначение.
const rnd = (seed, a, b, c, tag) => {
  let h = (seed >>> 0);
  h = mix32((h + Math.imul((a | 0) + 1, 0x9e3779b1)) >>> 0);
  h = mix32((h ^ Math.imul((b | 0) + 0x85ebca6b, 0x85ebca6b)) >>> 0);
  h = mix32((h + Math.imul((c | 0) + 1, 0xc2b2ae35)) >>> 0);
  h = mix32((h ^ Math.imul((tag | 0) + 1, 0x27d4eb2f)) >>> 0);
  return h / 4294967296;
};

export const run = (o, world) => {
  const opts = o || {};
  const teams = Math.max(0, Math.floor(num(opts.teams, 50)));
  const months = Math.max(0, Math.floor(num(opts.months, 120)));
  const subRaw = clamp(num(opts.sub, 0.35), 0, 1);
  const fullFree = subRaw >= 1 - 1e-12;
  const sub = fullFree ? 1 : subRaw;
  const store = Math.max(0, Math.floor(num(opts.store, 3)));
  const shop = Math.floor(num(opts.shop, 1));
  const mix = Math.floor(num(opts.mix, 1)) === 1 ? 1 : 0;
  const exportRate = Math.max(0, num(opts.exportRate, 0.6));
  const lag = Math.max(0, Math.floor(num(opts.lag, 2)));
  const discount = Math.max(0, num(opts.discount, 0.7));
  const living = Math.max(0, num(opts.living, 24));
  const reserve = Math.max(0, num(opts.reserve, 6));
  const review = Math.max(1, Math.floor(num(opts.review, 3)));
  const budget = Math.max(0, num(opts.budget, 1800));
  const exitOn = num(opts.exit, 1) !== 0;
  const adaptiveOn = num(opts.adaptive, 1) !== 0;
  const seed = Math.floor(num(opts.seed, 1847)) >>> 0;

  const storyOn = seed === 1847 && teams === 50 && months === 120 &&
    Math.abs(living - 24) < 1e-9 && Math.abs(reserve - 6) < 1e-9 &&
    review === 3 && Math.abs(budget - 1800) < 1e-9 &&
    Math.abs(sub - 0.35) < 1e-9 && store === 3 && shop === 1 &&
    mix === 1 && adaptiveOn && exitOn && lag === 2 &&
    Math.abs(discount - 0.7) < 1e-9 &&
    (Math.abs(exportRate - 0.6) < 1e-9 || exportRate === 0);

  const rawSites = world && Array.isArray(world.sites) ? world.sites : [];
  const S = rawSites.length;
  const siteF = new Int32Array(S);
  const siteZone = new Float64Array(S);
  const siteGood = new Float64Array(S);
  const siteCap = new Float64Array(S);
  const siteGrowth = new Float64Array(S);
  const sitePrice = new Float64Array(S);
  const siteStock = new Float64Array(S);
  let maxF = 4;
  for (let i = 0; i < S; i++) {
    const src = rawSites[i] || {};
    const f = Math.floor(num(src.f, 0));
    const z = Math.max(0, Math.floor(num(src.zone, 0)));
    const g = Math.floor(num(src.good, i));
    const gr = Math.max(0, num(src.growth, 0));
    const cp = Math.max(0, num(src.cap, 0));
    const pr = Math.max(1e-6, num(src.price, 100));
    siteF[i] = f;
    siteZone[i] = z;
    siteGood[i] = g;
    siteCap[i] = cp;
    siteGrowth[i] = gr;
    sitePrice[i] = pr;
    siteStock[i] = cp;
    if (f > maxF) maxF = f;
  }

  const famGoodsSet = Array.from({ length: maxF + 1 }, () => new Set());
  const famPriceSum = new Float64Array(maxF + 1);
  const famPriceCnt = new Int32Array(maxF + 1);
  const goodFam = new Map();
  const uniqueGoods = new Set();
  for (let i = 0; i < S; i++) {
    const f = siteF[i];
    const g = siteGood[i];
    famGoodsSet[f].add(g);
    famPriceSum[f] += sitePrice[i];
    famPriceCnt[f] += 1;
    goodFam.set(g, f);
    uniqueGoods.add(g);
  }
  const familyPrice = new Float64Array(maxF + 1);
  const familyGoods = Array.from({ length: maxF + 1 }, () => []);
  const canonical = new Int32Array(maxF + 1).fill(-1);
  for (let f = 0; f <= maxF; f++) {
    familyPrice[f] = famPriceCnt[f] > 0 ? famPriceSum[f] / famPriceCnt[f] : ([90, 105, 125, 155, 190][f] || 100);
    const arr = Array.from(famGoodsSet[f]).sort((a, b) => a - b);
    familyGoods[f] = arr;
    if (arr.length > 0) canonical[f] = arr[0];
  }

  const weightSrc = world && world.weights;
  const goodWeight = new Map();
  let totalW = 0;
  for (const g of uniqueGoods) {
    let w = 0;
    if (Array.isArray(weightSrc)) w = num(weightSrc[g], 0);
    else if (weightSrc && typeof weightSrc === 'object') w = num(weightSrc[g], 0);
    if (w < 0) w = 0;
    goodWeight.set(g, w);
    totalW += w;
  }
  if (!(totalW > 0)) {
    const u = uniqueGoods.size || 1;
    for (const g of uniqueGoods) goodWeight.set(g, 1 / u);
    totalW = 1;
  }
  const famWeight = new Float64Array(maxF + 1);
  for (const g of uniqueGoods) {
    const f = goodFam.get(g);
    famWeight[f] += goodWeight.get(g);
  }
  const famShare = new Float64Array(maxF + 1);
  for (let f = 0; f <= maxF; f++) {
    let sh = totalW > 0 ? famWeight[f] / totalW : 0;
    if (fullFree) sh = Math.round(sh * 1e12) / 1e12;
    famShare[f] = sh;
  }

  let rawBudget = 0;
  let goodsBudget = 0;
  if (shop === 0) {
    rawBudget = budget;
    goodsBudget = 0;
  } else if (shop === 2) {
    rawBudget = budget;
    goodsBudget = budget * 0.3;
  } else {
    rawBudget = budget * 0.7;
    goodsBudget = budget * 0.3;
  }
  let masterRaw = 0;
  let directRaw = 0;
  let freeDirect = 0;
  let freeMaster = 0;
  if (goodsBudget <= 1e-12) {
    masterRaw = 0;
    directRaw = rawBudget;
    freeDirect = fullFree ? 1 : sub;
    freeMaster = 0;
  } else {
    masterRaw = rawBudget * MASTER_SHARE;
    directRaw = rawBudget - masterRaw;
    freeDirect = mix === 1 ? (fullFree ? 1 : Math.min(1, 2 * sub)) : (fullFree ? 1 : sub);
    freeMaster = mix === 1 ? (fullFree ? 1 : Math.max(0, 2 * sub - 1)) : (fullFree ? 1 : sub);
  }

  const initCash = reserve * living + 30;
  const teamList = new Array(teams);
  for (let i = 0; i < teams; i++) {
    const skill = 0.8 + 0.4 * rnd(seed, i, 0, 0, 11);
    const fixedTarget = S > 0 ? (Math.floor(rnd(seed, i, 0, 7, 12) * S) % S) : -1;
    const siteNoise = new Float64Array(S);
    for (let si = 0; si < S; si++) siteNoise[si] = (rnd(seed, i, si, 9, 13) - 0.5) * 0.16;
    teamList[i] = {
      id: i, cash: initCash, alive: true, skill, fixedTarget, siteNoise,
      ownSig: new Float64Array(S).fill(-1),
      lastSite: -1, switches: 0, trips: 0,
      totalRaw: 0, totalInput: 0, totalExport: 0,
      totalTravel: 0, totalUpkeep: 0, totalRent: 0,
      curRaw: 0, curInput: 0, curExport: 0,
      curTravel: 0, curUpkeep: 0, curRent: 0,
      netHistory: [], hist: storyOn ? [] : null,
      tmpBefore: initCash, target: -1, didTrip: false, didSwitch: false,
      exitReason: '', exitMonth: -1
    };
  }

  const income = (tm, amount, kind) => {
    if (!(amount > 0)) return;
    tm.cash += amount;
    if (kind === 0) { tm.curRaw += amount; tm.totalRaw += amount; }
    else if (kind === 1) { tm.curInput += amount; tm.totalInput += amount; }
    else { tm.curExport += amount; tm.totalExport += amount; }
  };
  const expense = (tm, amount, kind) => {
    if (!(amount > 0)) return;
    tm.cash -= amount;
    if (kind === 0) { tm.curTravel += amount; tm.totalTravel += amount; }
    else if (kind === 1) { tm.curUpkeep += amount; tm.totalUpkeep += amount; }
    else { tm.curRent += amount; tm.totalRent += amount; }
  };

  const famExp = new Float64Array(maxF + 1);
  const goodExp = new Map();
  for (let f = 0; f <= maxF; f++) famExp[f] = familyPrice[f] * INIT_CLEAR;
  for (const g of uniqueGoods) {
    const f = goodFam.get(g);
    goodExp.set(g, familyPrice[f] * INIT_CLEAR);
  }

  let visitsPrev = new Int32Array(S);
  let visitsCur = new Int32Array(S);
  let harvestPrev = new Float64Array(S);
  let harvestCur = new Float64Array(S);
  const beforeGrow = new Float64Array(S);
  const afterGrow = new Float64Array(S);
  const siteExtract = new Float64Array(S);
  const siteTeams = Array.from({ length: S }, () => []);
  const teamBatches = Array.from({ length: teams }, () => []);

  let batches = [];
  const surplusHistory = new Array(months);

  let harvestedTotal = 0, rawTotal = 0, inputsTotal = 0, goodsTotal = 0;
  let exportedTotal = 0, agedSoldTotal = 0, agedRawTotal = 0, agedInputTotal = 0, agedExportTotal = 0;
  let wastedTotal = 0, surplusTotal = 0;
  let rawCashTotal = 0, inputCashTotal = 0, exportCashTotal = 0, finalCashTotal = 0, craftTotal = 0;
  let travelTotal = 0, upkeepTotal = 0, rentTotal = 0;
  let tripsTotal = 0, switchesTotal = 0, brokeTotal = 0, changedTotal = 0, teamMonthsTotal = 0;
  let merchantNetTotal = 0, merchantRevenueTotal = 0, exportTransportTotal = 0;
  let exportPotentialTotal = 0, exportObservedTotal = 0;
  let fieldLossTotal = 0, overflowTotal = 0, spoilageTotal = 0;
  let expiredTotal = 0, exitWasteTotal = 0, store0WasteTotal = 0;
  let stockError = 0, cashError = 0;
  const monthly = [];

  let mRawQty = 0, mInputQty = 0, mGoodsQty = 0, mExportQty = 0;
  let mAgedQty = 0, mAgedRaw = 0, mAgedInput = 0, mAgedExport = 0;
  let mWasted = 0, mSurplus = 0;
  let mRawCash = 0, mInputCash = 0, mExportCash = 0, mFinalCash = 0, mCraft = 0;
  let mTravel = 0, mUpkeep = 0, mRent = 0;
  let mTrips = 0, mSwitches = 0, mBroke = 0, mChanged = 0;
  let mMerchantNet = 0, mMerchantRev = 0, mExportTransport = 0;
  let mExportPotential = 0, mExportObserved = 0;
  let mHarvested = 0, mFieldLoss = 0, mOverflow = 0, mSpoilage = 0;
  let mExpired = 0, mExitWaste = 0, mStore0Waste = 0;

  const takeBatches = (filterFn, qtyNeed, priceFor, kind, snap) => {
    let left = qtyNeed;
    if (!(left > 1e-12) || batches.length === 0) return 0;
    const list = [];
    for (let i = 0; i < batches.length; i++) {
      const b = batches[i];
      if (b.qty > 1e-12 && filterFn(b)) list.push(b);
    }
    if (list.length === 0) return 0;
    list.sort((a, b) => (a.born - b.born) || (a.team - b.team));
    let idx = 0;
    let actual = 0;
    while (left > 1e-12 && idx < list.length) {
      const born = list[idx].born;
      let end = idx;
      let groupQty = 0;
      while (end < list.length && list[end].born === born) {
        groupQty += list[end].qty;
        end++;
      }
      if (!(groupQty > 1e-12)) { idx = end; continue; }
      const takeTotal = Math.min(left, groupQty);
      const full = takeTotal >= groupQty - 1e-12;
      const frac = full ? 1 : takeTotal / groupQty;
      for (let j = idx; j < end; j++) {
        const b = list[j];
        const take = full ? b.qty : b.qty * frac;
        if (take <= 1e-15) continue;
        const val = take * priceFor(b);
        b.qty -= take;
        if (b.qty < 1e-10) {
          if (b.qty > 1e-15) mWasted += b.qty;
          b.qty = 0;
        }
        const tm = teamList[b.team];
        income(tm, val, kind);
        if (kind === 0) { mRawQty += take; mRawCash += val; }
        else if (kind === 1) { mInputQty += take; mInputCash += val; }
        else { mExportQty += take; mExportCash += val; }
        if (b.born < tNow) {
          mAgedQty += take;
          if (kind === 0) mAgedRaw += take;
          else if (kind === 1) mAgedInput += take;
          else mAgedExport += take;
        }
        if (snap) {
          snap.famRev[b.f] += val;
          snap.famSold[b.f] += take;
          if (!fullFree && snap.goodRev) {
            snap.goodRev.set(b.good, (snap.goodRev.get(b.good) || 0) + val);
            snap.goodSold.set(b.good, (snap.goodSold.get(b.good) || 0) + take);
          }
        }
        actual += take;
      }
      left -= takeTotal;
      idx = end;
    }
    return actual;
  };

  let tNow = 0;

  for (let t = 0; t < months; t++) {
    tNow = t;
    mRawQty = 0; mInputQty = 0; mGoodsQty = 0; mExportQty = 0;
    mAgedQty = 0; mAgedRaw = 0; mAgedInput = 0; mAgedExport = 0;
    mWasted = 0; mSurplus = 0;
    mRawCash = 0; mInputCash = 0; mExportCash = 0; mFinalCash = 0; mCraft = 0;
    mTravel = 0; mUpkeep = 0; mRent = 0;
    mTrips = 0; mSwitches = 0; mBroke = 0; mChanged = 0;
    mMerchantNet = 0; mMerchantRev = 0; mExportTransport = 0;
    mExportPotential = 0; mExportObserved = 0;
    mHarvested = 0; mFieldLoss = 0; mOverflow = 0; mSpoilage = 0;
    mExpired = 0; mExitWaste = 0; mStore0Waste = 0;

    let startAlive = 0;
    for (let i = 0; i < teams; i++) {
      const tm = teamList[i];
      if (tm.alive) {
        startAlive++;
        tm.curRaw = 0; tm.curInput = 0; tm.curExport = 0;
        tm.curTravel = 0; tm.curUpkeep = 0; tm.curRent = 0;
        tm.target = -1; tm.didTrip = false; tm.didSwitch = false;
        if (storyOn) tm.tmpBefore = tm.cash;
      }
    }
    teamMonthsTotal += startAlive;

    const snap = {
      famOff: new Float64Array(maxF + 1),
      famRev: new Float64Array(maxF + 1),
      famSold: new Float64Array(maxF + 1),
      goodOff: fullFree ? null : new Map(),
      goodRev: fullFree ? null : new Map(),
      goodSold: fullFree ? null : new Map()
    };

    for (let s = 0; s < S; s++) {
      beforeGrow[s] = siteStock[s];
      let after = siteStock[s] + siteGrowth[s];
      if (after > siteCap[s]) after = siteCap[s];
      if (after < 0) after = 0;
      siteStock[s] = after;
      afterGrow[s] = after;
    }
    visitsCur.fill(0);
    harvestCur.fill(0);

    for (let i = 0; i < teams; i++) {
      const tm = teamList[i];
      if (!tm.alive) continue;
      let target = -1;
      if (S > 0) {
        if (!adaptiveOn) {
          target = tm.fixedTarget >= 0 && tm.fixedTarget < S ? tm.fixedTarget : -1;
        } else {
          let best = -Infinity;
          let bestSite = -1;
          for (let si = 0; si < S; si++) {
            const f = siteF[si];
            let sig = famExp[f];
            if (!fullFree) {
              const ge = goodExp.get(siteGood[si]);
              if (ge !== undefined) sig = 0.72 * sig + 0.28 * ge;
            }
            const own = tm.ownSig[si];
            if (own >= 0) sig = 0.78 * sig + 0.22 * own;
            const zone = siteZone[si];
            const visits = visitsPrev[si];
            const comp = 1 / (1 + 0.3 * Math.max(0, visits - 1));
            let stockSig = 1;
            if (visits > 0) {
              const perVisit = harvestPrev[si] / Math.max(1, visits);
              stockSig = Math.min(1.15, Math.max(0.2, perVisit / 0.88));
            }
            const risk = Math.min(0.6, (FIELD_BASE + FIELD_ZONE * zone + FIELD_VAR * 0.5) * tm.skill);
            const travel = TRAVEL_BASE + TRAVEL_ZONE * zone;
            const expected = sig * comp * stockSig * (1 - risk) - travel +
              tm.siteNoise[si] * familyPrice[f];
            if (expected > best) { best = expected; bestSite = si; }
          }
          if (best > 1e-9 && bestSite >= 0) target = bestSite;
        }
      }
      if (target >= 0 && target < S) {
        const travelCost = TRAVEL_BASE + TRAVEL_ZONE * siteZone[target];
        const canPay = exitOn ? (tm.cash >= travelCost - 1e-9) : true;
        if (canPay) {
          expense(tm, travelCost, 0);
          mTravel += travelCost;
          mTrips++;
          tm.trips++;
          if (tm.lastSite >= 0 && tm.lastSite !== target) {
            tm.switches++;
            mSwitches++;
            tm.didSwitch = true;
          }
          tm.lastSite = target;
          tm.target = target;
          tm.didTrip = true;
          siteTeams[target].push(tm.id);
          visitsCur[target]++;
        }
      }
    }

    for (let s = 0; s < S; s++) {
      const list = siteTeams[s];
      const avail = siteStock[s];
      let per = 0;
      let totalExtract = 0;
      if (list.length > 0) {
        per = avail >= list.length ? 1 : (avail > 0 ? avail / list.length : 0);
        totalExtract = per * list.length;
        siteStock[s] = Math.max(0, avail - totalExtract);
        const zone = siteZone[s];
        for (let li = 0; li < list.length; li++) {
          const id = list[li];
          const tm = teamList[id];
          if (per > 1e-12) {
            const lossFrac = clamp((FIELD_BASE + FIELD_ZONE * zone +
              FIELD_VAR * rnd(seed, id, s, t, 21)) * tm.skill, 0, 0.65);
            const got = per * (1 - lossFrac);
            const lost = per - got;
            mFieldLoss += lost;
            if (got > 1e-12) {
              batches.push({ team: id, f: siteF[s], good: siteGood[s], qty: got, born: t });
              mHarvested += got;
              harvestCur[s] += got;
            }
          }
        }
        list.length = 0;
      }
      siteExtract[s] = totalExtract;
      const siteErr = Math.abs(afterGrow[s] - siteExtract[s] - siteStock[s]);
      if (siteErr > stockError) stockError = siteErr;
    }

    for (let i = 0; i < batches.length; i++) {
      const b = batches[i];
      if (b.qty <= 1e-12) continue;
      snap.famOff[b.f] += b.qty;
      if (!fullFree && snap.goodOff) {
        snap.goodOff.set(b.good, (snap.goodOff.get(b.good) || 0) + b.qty);
      }
    }

    if (goodsBudget > 1e-12 && masterRaw > 1e-12) {
      let orderNeedSum = 0;
      let rawNeedSum = 0;
      const recBase = new Float64Array(RECIPES.length);
      const recOrderBase = new Float64Array(RECIPES.length);
      for (let ri = 0; ri < RECIPES.length; ri++) {
        const r = RECIPES[ri];
        const bp0 = familyPrice[r.f0] !== undefined ? familyPrice[r.f0] : 100;
        const bp1 = familyPrice[r.f1] !== undefined ? familyPrice[r.f1] : 100;
        recBase[ri] = r.n0 * bp0 + r.n1 * bp1;
        recOrderBase[ri] = recBase[ri] + r.work;
        orderNeedSum += r.cap * recOrderBase[ri];
        rawNeedSum += r.cap * recBase[ri];
      }
      for (let ri = 0; ri < RECIPES.length; ri++) {
        const r = RECIPES[ri];
        const p0 = familyPrice[r.f0] !== undefined ? familyPrice[r.f0] : 100;
        const p1 = familyPrice[r.f1] !== undefined ? familyPrice[r.f1] : 100;
        const baseCost = recBase[ri];
        const rawCostExact = baseCost * PREMIUM;
        const orderCostBase = recOrderBase[ri];
        const orderCostExact = rawCostExact + r.work;
        const recBudget = rawNeedSum > 0 ? masterRaw * (r.cap * baseCost) / rawNeedSum : 0;
        const exactBudget = recBudget * (1 - freeMaster);
        const freeBudget = recBudget * freeMaster;
        const goodsAlloc = orderNeedSum > 0 ? goodsBudget * (r.cap * orderCostBase) / orderNeedSum : 0;
        let goodsLeft = goodsAlloc;
        let qMade = 0;

        if (exactBudget > 1e-12 && goodsLeft > 1e-12) {
          let q = Math.min(r.cap, exactBudget / rawCostExact, goodsLeft / orderCostExact);
          const c0 = canonical[r.f0];
          const c1 = canonical[r.f1];
          if (c0 < 0 || c1 < 0) q = 0;
          if (q > 1e-12) {
            let av0 = 0, av1 = 0;
            for (let bi = 0; bi < batches.length; bi++) {
              const b = batches[bi];
              if (b.qty <= 1e-12) continue;
              if (b.f === r.f0 && b.good === c0) av0 += b.qty;
              if (b.f === r.f1 && b.good === c1) av1 += b.qty;
            }
            q = Math.min(q, av0 / r.n0, av1 / r.n1);
          }
          if (q > 1e-12) {
            const need0 = q * r.n0;
            const need1 = q * r.n1;
            takeBatches((b) => b.f === r.f0 && b.good === c0, need0, () => p0 * PREMIUM, 1, snap);
            takeBatches((b) => b.f === r.f1 && b.good === c1, need1, () => p1 * PREMIUM, 1, snap);
            const workPaid = q * r.work;
            mCraft += workPaid;
            goodsLeft = Math.max(0, goodsLeft - q * orderCostExact);
            mGoodsQty += q;
            qMade += q;
          }
        }

        if (freeBudget > 1e-12 && goodsLeft > 1e-12) {
          let q = Math.min(r.cap - qMade, freeBudget / baseCost, goodsLeft / orderCostBase);
          if (q > 1e-12) {
            let av0 = 0, av1 = 0;
            for (let bi = 0; bi < batches.length; bi++) {
              const b = batches[bi];
              if (b.qty <= 1e-12) continue;
              if (b.f === r.f0) av0 += b.qty;
              if (b.f === r.f1) av1 += b.qty;
            }
            q = Math.min(q, av0 / r.n0, av1 / r.n1);
          }
          if (q > 1e-12) {
            const need0 = q * r.n0;
            const need1 = q * r.n1;
            takeBatches((b) => b.f === r.f0, need0, () => p0, 1, snap);
            takeBatches((b) => b.f === r.f1, need1, () => p1, 1, snap);
            const workPaid = q * r.work;
            mCraft += workPaid;
            goodsLeft = Math.max(0, goodsLeft - q * orderCostBase);
            mGoodsQty += q;
          }
        }
      }
      mFinalCash = mInputCash + mCraft;
    }

    if (directRaw > 1e-12 && batches.length > 0) {
      for (let f = 0; f <= maxF; f++) {
        const famB = directRaw * famShare[f];
        if (!(famB > 1e-12)) continue;
        const price = familyPrice[f];
        const exactFam = famB * (1 - freeDirect);
        if (exactFam > 1e-12 && famWeight[f] > 1e-12) {
          const goodsF = familyGoods[f];
          for (let gi = 0; gi < goodsF.length; gi++) {
            const g = goodsF[gi];
            const w = goodWeight.get(g) || 0;
            if (!(w > 0)) continue;
            const money = exactFam * (w / famWeight[f]);
            const need = money / price;
            if (need > 1e-12) {
              takeBatches((b) => b.f === f && b.good === g, need, () => price, 0, snap);
            }
          }
        }
        const freeFam = famB * freeDirect;
        if (freeFam > 1e-12) {
          const need = freeFam / price;
          if (need > 1e-12) {
            takeBatches((b) => b.f === f, need, () => price, 0, snap);
          }
        }
      }
    }

    let surplusSum = 0;
    const surplusByFam = new Float64Array(maxF + 1);
    for (let i = 0; i < batches.length; i++) {
      const b = batches[i];
      if (b.qty <= 1e-12) continue;
      surplusSum += b.qty;
      surplusByFam[b.f] += b.qty;
    }
    mSurplus = surplusSum;
    surplusHistory[t] = surplusByFam;

    if (exportRate > 1e-12 && t >= lag && lag >= 0 && t - lag < months && surplusHistory[t - lag]) {
      const hist = surplusHistory[t - lag];
      const curAvail = new Float64Array(maxF + 1);
      for (let i = 0; i < batches.length; i++) {
        const b = batches[i];
        if (b.qty > 1e-12) curAvail[b.f] += b.qty;
      }
      const desired = new Float64Array(maxF + 1);
      for (let f = 0; f <= maxF; f++) {
        const h = hist[f] || 0;
        if (h > 1e-12) {
          const observed = exportRate * h;
          mExportObserved += observed;
          const price = familyPrice[f];
          const buyPrice = price * discount;
          const margin = price * EXPORT_RESALE - buyPrice - EXPORT_TRANSPORT;
          let coeff = 0;
          if (margin > 1e-12) coeff = clamp(margin / (price * 0.25), 0, 1);
          const pot = observed * coeff;
          desired[f] = pot;
          mExportPotential += pot;
        }
      }
      const alloc = new Float64Array(maxF + 1);
      let totalLots = 0;
      let totalCost = 0;
      for (let f = 0; f <= maxF; f++) {
        alloc[f] = Math.min(desired[f], curAvail[f]);
        totalLots += alloc[f];
        totalCost += alloc[f] * familyPrice[f] * discount;
      }
      let scale = 1;
      if (totalLots > EXPORT_CAP && totalLots > 0) scale = Math.min(scale, EXPORT_CAP / totalLots);
      if (totalCost > EXPORT_BUDGET && totalCost > 0) scale = Math.min(scale, EXPORT_BUDGET / totalCost);
      if (scale < 1) {
        for (let f = 0; f <= maxF; f++) alloc[f] *= scale;
      }
      for (let f = 0; f <= maxF; f++) {
        const q = alloc[f];
        if (!(q > 1e-12)) continue;
        const price = familyPrice[f];
        const buyPrice = price * discount;
        const got = takeBatches((b) => b.f === f, q, () => buyPrice, 2, snap);
        if (got > 1e-12) {
          mMerchantRev += got * price * EXPORT_RESALE;
          mExportTransport += got * EXPORT_TRANSPORT;
          mMerchantNet += got * (price * EXPORT_RESALE - buyPrice - EXPORT_TRANSPORT);
        }
      }
    }

    if (store <= 0) {
      for (let i = 0; i < batches.length; i++) {
        const b = batches[i];
        if (b.qty > 1e-12) {
          mWasted += b.qty;
          mStore0Waste += b.qty;
        }
        b.qty = 0;
      }
      batches = [];
    } else {
      let kept = [];
      for (let i = 0; i < batches.length; i++) {
        const b = batches[i];
        if (b.qty <= 1e-14) { b.qty = 0; continue; }
        if (t - b.born >= store) {
          mWasted += b.qty;
          mExpired += b.qty;
          b.qty = 0;
          continue;
        }
        const loss = b.qty * SPOIL;
        if (loss > 1e-14) {
          b.qty -= loss;
          mWasted += loss;
          mSpoilage += loss;
        }
        if (b.qty > 1e-10) {
          kept.push(b);
          teamBatches[b.team].push(b);
        } else {
          if (b.qty > 1e-15) { mWasted += b.qty; mSpoilage += b.qty; }
          b.qty = 0;
        }
      }
      batches = [];
      for (let id = 0; id < teams; id++) {
        const arr = teamBatches[id];
        if (arr.length === 0) continue;
        arr.sort((a, b) => (a.born - b.born) || (a.team - b.team));
        let total = 0;
        for (let j = 0; j < arr.length; j++) total += arr[j].qty;
        let keptArr = arr;
        if (total > STORE_CAP) {
          keptArr = [];
          let keep = STORE_CAP;
          for (let j = 0; j < arr.length; j++) {
            const b = arr[j];
            if (keep <= 1e-12) {
              mOverflow += b.qty;
              mWasted += b.qty;
              b.qty = 0;
            } else if (b.qty <= keep + 1e-12) {
              keptArr.push(b);
              keep -= b.qty;
            } else {
              const over = b.qty - keep;
              b.qty = keep;
              keptArr.push(b);
              mOverflow += over;
              mWasted += over;
              keep = 0;
            }
          }
        }
        let stored = 0;
        for (let j = 0; j < keptArr.length; j++) {
          stored += keptArr[j].qty;
          if (keptArr[j].qty > 1e-10) batches.push(keptArr[j]);
          else {
            if (keptArr[j].qty > 1e-15) mWasted += keptArr[j].qty;
            keptArr[j].qty = 0;
          }
        }
        if (stored > 1e-12) {
          const rent = stored * RENT_RATE;
          expense(teamList[id], rent, 2);
          mRent += rent;
        }
        arr.length = 0;
      }
    }

    for (let i = 0; i < teams; i++) {
      const tm = teamList[i];
      if (!tm.alive) continue;
      if (living > 0) {
        expense(tm, living, 1);
        mUpkeep += living;
      }
      const teamIncome = tm.curRaw + tm.curInput + tm.curExport;
      const teamCost = tm.curTravel + tm.curUpkeep + tm.curRent;
      const net = teamIncome - teamCost;
      tm.netHistory.push(net);
      const fullWindow = (t + 1) >= review;
      let windowSum = 0;
      if (fullWindow) {
        const hlen = tm.netHistory.length;
        for (let k = 0; k < review; k++) windowSum += tm.netHistory[hlen - 1 - k] || 0;
      }
      let reason = '';
      if (exitOn) {
        if (tm.cash <= 1e-9) {
          reason = 'broke';
          tm.alive = false;
          tm.exitReason = 'broke';
          tm.exitMonth = t;
          mBroke++;
        } else if (fullWindow && windowSum < -1e-9 && tm.cash < 2 * living - 1e-12) {
          reason = 'changed';
          tm.alive = false;
          tm.exitReason = 'changed';
          tm.exitMonth = t;
          mChanged++;
        }
      }
      if (tm.didTrip && tm.target >= 0) {
        const old = tm.ownSig[tm.target];
        tm.ownSig[tm.target] = old < 0 ? teamIncome : 0.5 * old + 0.5 * teamIncome;
      }
      if (storyOn && tm.hist) {
        tm.hist.push({
          m: t, before: tm.tmpBefore, after: tm.cash,
          target: tm.target, didTrip: tm.didTrip, sw: tm.didSwitch,
          net, win: windowSum, full: fullWindow, reason,
          reviewRisk: fullWindow && windowSum < -1e-9 && tm.cash < 2 * living
        });
      }
    }

    const survivorBatches = [];
    for (let i = 0; i < batches.length; i++) {
      const b = batches[i];
      if (b.qty <= 1e-12) {
        if (b.qty > 0) mWasted += b.qty;
        b.qty = 0;
        continue;
      }
      if (!teamList[b.team].alive) {
        mWasted += b.qty;
        mExitWaste += b.qty;
        b.qty = 0;
      } else {
        survivorBatches.push(b);
      }
    }
    batches = survivorBatches;

    let invEnd = 0;
    let aliveEnd = 0;
    for (let i = 0; i < teams; i++) if (teamList[i].alive) aliveEnd++;
    for (let i = 0; i < batches.length; i++) invEnd += batches[i].qty;

    monthly.push({
      alive: clean(aliveEnd),
      broke: clean(mBroke),
      changed: clean(mChanged),
      rawCash: clean(mRawCash),
      inputCash: clean(mInputCash),
      finalCash: clean(mFinalCash),
      exportCash: clean(mExportCash),
      exported: clean(mExportQty),
      surplus: clean(mSurplus),
      travel: clean(mTravel),
      upkeep: clean(mUpkeep),
      rent: clean(mRent),
      inventory: clean(invEnd)
    });

    harvestedTotal += mHarvested;
    rawTotal += mRawQty;
    inputsTotal += mInputQty;
    goodsTotal += mGoodsQty;
    exportedTotal += mExportQty;
    agedSoldTotal += mAgedQty;
    agedRawTotal += mAgedRaw;
    agedInputTotal += mAgedInput;
    agedExportTotal += mAgedExport;
    wastedTotal += mWasted;
    surplusTotal += mSurplus;
    rawCashTotal += mRawCash;
    inputCashTotal += mInputCash;
    exportCashTotal += mExportCash;
    finalCashTotal += mFinalCash;
    craftTotal += mCraft;
    travelTotal += mTravel;
    upkeepTotal += mUpkeep;
    rentTotal += mRent;
    tripsTotal += mTrips;
    switchesTotal += mSwitches;
    brokeTotal += mBroke;
    changedTotal += mChanged;
    merchantNetTotal += mMerchantNet;
    merchantRevenueTotal += mMerchantRev;
    exportTransportTotal += mExportTransport;
    exportPotentialTotal += mExportPotential;
    exportObservedTotal += mExportObserved;
    fieldLossTotal += mFieldLoss;
    overflowTotal += mOverflow;
    spoilageTotal += mSpoilage;
    expiredTotal += mExpired;
    exitWasteTotal += mExitWaste;
    store0WasteTotal += mStore0Waste;

    const matErr = Math.abs(harvestedTotal -
      (rawTotal + inputsTotal + exportedTotal + wastedTotal + invEnd));
    if (matErr > stockError) stockError = matErr;

    let actualBalance = 0;
    for (let i = 0; i < teams; i++) {
      const tm = teamList[i];
      actualBalance += tm.cash;
      const expected = initCash + tm.totalRaw + tm.totalInput + tm.totalExport -
        tm.totalTravel - tm.totalUpkeep - tm.totalRent;
      const err = Math.abs(tm.cash - expected);
      if (err > cashError) cashError = err;
    }
    const expectedBalance = teams * initCash + rawCashTotal + inputCashTotal + exportCashTotal -
      travelTotal - upkeepTotal - rentTotal;
    const balErr = Math.abs(actualBalance - expectedBalance);
    if (balErr > cashError) cashError = balErr;

    for (let f = 0; f <= maxF; f++) {
      if (snap.famOff[f] > 1e-9) {
        const realized = snap.famRev[f] / snap.famOff[f];
        famExp[f] = 0.5 * famExp[f] + 0.5 * realized;
      }
    }
    if (!fullFree) {
      for (const g of uniqueGoods) {
        const off = snap.goodOff ? (snap.goodOff.get(g) || 0) : 0;
        if (off > 1e-9) {
          const rev = snap.goodRev ? (snap.goodRev.get(g) || 0) : 0;
          const f = goodFam.get(g);
          const prev = goodExp.get(g);
          goodExp.set(g, 0.5 * (prev !== undefined ? prev : familyPrice[f] * INIT_CLEAR) + 0.5 * (rev / off));
        }
      }
    }

    const tmpVisits = visitsPrev;
    visitsPrev = visitsCur;
    visitsCur = tmpVisits;
    const tmpHarvest = harvestPrev;
    harvestPrev = harvestCur;
    harvestCur = tmpHarvest;
  }

  let alive = 0;
  let profitable = 0;
  let balance = 0;
  for (let i = 0; i < teams; i++) {
    const tm = teamList[i];
    balance += tm.cash;
    if (tm.alive) {
      alive++;
      const h = tm.netHistory;
      const len = Math.min(12, h.length);
      let sum = 0;
      for (let j = h.length - len; j < h.length; j++) sum += h[j];
      if (sum >= -1e-9) profitable++;
    }
  }
  let inventoryFinal = 0;
  let inventoryValue = 0;
  for (let i = 0; i < batches.length; i++) {
    const b = batches[i];
    inventoryFinal += b.qty;
    inventoryValue += b.qty * (familyPrice[b.f] || 0);
  }

  const metrics = {
    alive: clean(alive),
    broke: clean(brokeTotal),
    changed: clean(changedTotal),
    teamMonths: clean(teamMonthsTotal),
    trips: clean(tripsTotal),
    switches: clean(switchesTotal),
    harvested: clean(harvestedTotal),
    raw: clean(rawTotal),
    inputs: clean(inputsTotal),
    goods: clean(goodsTotal),
    exported: clean(exportedTotal),
    wasted: clean(wastedTotal),
    inventory: clean(inventoryFinal),
    agedSold: clean(agedSoldTotal),
    surplus: clean(surplusTotal),
    rawCash: clean(rawCashTotal),
    inputCash: clean(inputCashTotal),
    exportCash: clean(exportCashTotal),
    finalCash: clean(finalCashTotal),
    merchantNet: clean(merchantNetTotal),
    travel: clean(travelTotal),
    upkeep: clean(upkeepTotal),
    rent: clean(rentTotal),
    balance: clean(balance),
    stockError: clean(stockError),
    cashError: clean(cashError),
    profitable: clean(profitable),
    initialTeams: clean(teams),
    initialCash: clean(initCash),
    initialBalance: clean(teams * initCash),
    craftCash: clean(craftTotal),
    fieldLoss: clean(fieldLossTotal),
    overflow: clean(overflowTotal),
    spoilage: clean(spoilageTotal),
    expired: clean(expiredTotal),
    exitWaste: clean(exitWasteTotal),
    store0Waste: clean(store0WasteTotal),
    inventoryValue: clean(inventoryValue),
    agedRaw: clean(agedRawTotal),
    agedInput: clean(agedInputTotal),
    agedExport: clean(agedExportTotal),
    merchantRevenue: clean(merchantRevenueTotal),
    exportTransport: clean(exportTransportTotal),
    exportObserved: clean(exportObservedTotal),
    exportPotential: clean(exportPotentialTotal),
    exportBuyRatio: clean(exportObservedTotal > 1e-12 ? exportedTotal / exportObservedTotal : 0),
    exportFillRatio: clean(exportPotentialTotal > 1e-12 ? exportedTotal / exportPotentialTotal : 0),
    storageCapPerTeam: clean(store > 0 ? STORE_CAP : 0),
    cityOutlay: clean(rawCashTotal + finalCashTotal)
  };

  let story = '';
  if (storyOn) {
    let best = null;
    let bestScore = -Infinity;
    for (let i = 0; i < teams; i++) {
      const tm = teamList[i];
      if (!tm.hist || tm.hist.length === 0) continue;
      let riskMonths = 0;
      for (let j = 0; j < tm.hist.length; j++) if (tm.hist[j].reviewRisk) riskMonths++;
      let score = (tm.alive ? 1000000 : 0) +
        (tm.exitReason === 'changed' ? 50000 : (tm.exitReason === 'broke' ? 10000 : 0)) +
        tm.switches * 200 + riskMonths * 20 + tm.trips * 2 + tm.id * 0.01;
      if (score > bestScore) { bestScore = score; best = tm; }
    }
    if (best && best.hist.length > 0) {
      const hist = best.hist;
      let key = null;
      if (best.exitMonth >= 0) {
        for (let j = 0; j < hist.length; j++) if (hist[j].m === best.exitMonth) { key = hist[j]; break; }
      }
      if (!key) {
        for (let j = 0; j < hist.length; j++) if (hist[j].reviewRisk) { key = hist[j]; break; }
      }
      if (!key) {
        for (let j = 0; j < hist.length; j++) if (hist[j].sw) { key = hist[j]; break; }
      }
      if (!key) key = hist[0];
      let idleCount = 0;
      for (let j = 0; j < hist.length; j++) if (!hist[j].didTrip) idleCount++;
      let riskRec = null;
      for (let j = 0; j < hist.length; j++) if (hist[j].reviewRisk) { riskRec = hist[j]; break; }
      const targetSite = key.didTrip && key.target >= 0 ? key.target : -1;
      const fam = targetSite >= 0 ? siteF[targetSite] : -1;
      const zone = targetSite >= 0 ? siteZone[targetSite] : -1;
      const mode = exportRate > 0 ? 'с обозом' : 'без обоза';
      let riskPart = '';
      if (riskRec) {
        riskPart = 'риск в мес.' + String(riskRec.m + 1) + ': поток ' +
          riskRec.win.toFixed(0) + ' за ' + String(review) + ' мес., касса ' +
          riskRec.after.toFixed(0) + ' < ' + (2 * living).toFixed(0);
      } else if (best.exitReason === 'broke') {
        riskPart = 'исчерпание в мес.' + String(best.exitMonth + 1) + ', касса ' + best.cash.toFixed(0);
      } else if (best.exitReason === 'changed') {
        riskPart = 'смена дела в мес.' + String(best.exitMonth + 1) + ', касса ' + best.cash.toFixed(0);
      } else {
        riskPart = 'порог ухода не достигнут (касса ' + best.cash.toFixed(0) +
          ', 2*житие ' + (2 * living).toFixed(0) + ')';
      }
      const action = key.didTrip ? 'поход' : 'простой';
      const place = targetSite >= 0 ? (' (семейство ' + String(fam) + ', ярус ' + String(zone) + ')') : '';
      let s = 'seed 1847, 50 команд, base, ' + mode + '. Капитан №' + String(best.id + 1) +
        ': старт ' + initCash.toFixed(0) + ', конец ' + best.cash.toFixed(0) +
        '; походов ' + String(best.trips) + ', простоев ' + String(idleCount) +
        ', смен участка ' + String(best.switches) + '; мес.' + String(key.m + 1) +
        ': до ' + key.before.toFixed(0) + ', после ' + key.after.toFixed(0) + ', ' +
        action + place + '; ' + riskPart + '; итог: ' +
        (best.alive ? 'остался' : (best.exitReason === 'broke' ? 'ушёл: касса исчерпана' : 'сменил дело')) + '.';
      if (s.length > 1400) s = s.slice(0, 1397) + '...';
      story = s;
    }
  }

  return { metrics, monthly, story };
};
