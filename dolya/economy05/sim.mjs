// Pure building blocks for the Ustye economic model. No state, no side effects.

// Deterministic value in [0,1) from world seed, agent, step and target.
export function roll(seed, agent, step, target) {
  let h = (seed | 0) ^ Math.imul(agent | 0, 0x9e3779b1);
  h = Math.imul(h ^ (h >>> 16), 0x85ebca6b);
  h ^= Math.imul((step | 0) + 0x7f4a7c15, 0xc2b2ae35);
  h = Math.imul(h ^ (h >>> 13), 0x27d4eb2f);
  h ^= Math.imul((target | 0) + 0x165667b1, 0x9e3779b1);
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

// Export limit for one family in one month. Month is 1-based.
// The limit is the smallest of current stock, convoy capacity and the
// lagged-trade pool; the pool uses the stock exactly `lag` months earlier.
// A non-positive merchant margin disables export. Shock blocks months 61..72.
export function exportLimit(o) {
  const stock = Math.max(0, Number(o.stock) || 0);
  const capacity = Math.max(0, Number(o.capacity) || 0);
  const rate = Math.max(0, Number(o.rate) || 0);
  const lag = Math.max(0, Math.floor(Number(o.lag) || 0));
  const month = Math.floor(Number(o.month) || 0);
  const discount = Number.isFinite(o.discount) ? o.discount : 0.7;
  const freight = Number.isFinite(o.freight) ? o.freight : 0;
  const unitPrice = 2000;
  const margin = unitPrice - unitPrice * discount - freight;
  if (margin <= 0) return 0;
  if (o.shock && month >= 61 && month <= 72) return 0;
  if (month <= lag) return 0;
  const prior = Math.max(0, Number(o.laggedStock) || 0);
  const pool = rate * prior;
  return Math.max(0, Math.min(stock, capacity, pool));
}

const BASE_LOCAL_BUDGET = 20000;
const BASE_RESIDENTS = 42;
const WORKING_CAPITAL = 150;
const HOUSE_RENT = 150;
const HOUSE_CAPACITY = 10;
const MAX_RENT_HOUSES = 4;
const STORAGE_RENT = 80;
const CONVOY_CAPACITY = 12;
const BASE_YIELD_PER_PERSON_DAY = 0.0085;
const SHOP_UNITS_PER_LOT = 5;
const SHOP_UNITS_PER_ORDER = 4;
const SHOP_MARGIN = 0.20;
const SHOP_COMMISSION = 0.08;
const TAVERN_INGREDIENT_PER_HIGH = 0.002;
const MAX_TEAMS = 160;
const ENTRY_RATE = 0.03;
const HIGH_ORDINARY_SHARE = 0.20;
const INN_HIGH_ORDINARY_SHARE = 0.12;

const FAMILY_PRICE = [1100, 900, 1500, 1900, 2400];
const GRADE_PRICE = [0.8, 1.0, 1.2, 1.4];
const RAW_FAMILY_SHARE = [0.24, 0.18, 0.16, 0.20, 0.22];
const RAW_GOOD_WEIGHTS = [0.4, 0.3, 0.2, 0.1];
const PERSONAL_COST = { captain: 116, veteran: 87, novice: 18 };

const SERVICE_META = {
  inn: { label: 'постоялый двор', wage: 90, upkeep: 40, open: 420, upgrade: 180, premium: 800 },
  tavern: { label: 'таверна', wage: 70, upkeep: 50, open: 360, upgrade: 140, premium: 650 },
  forge: { label: 'кузница', wage: 240, upkeep: 60, open: 520, upgrade: 200, premium: 900 },
  shop: { label: 'лавка', wage: 80, upkeep: 50, open: 300, upgrade: 120, premium: 550 },
  depot: { label: 'склад', wage: 60, upkeep: 30, open: 260, upgrade: 100, premium: 450 },
  healer: { label: 'лекарь', wage: 180, upkeep: 40, open: 300, upgrade: 120, premium: 600 },
  mage: { label: 'маг', wage: 320, upkeep: 80, open: 650, upgrade: 220, premium: 1100 },
  alchemy: { label: 'алхимик', wage: 200, upkeep: 50, open: 420, upgrade: 150, premium: 750 }
};

const RECIPES = [
  { key: 'blade', svc: 'forge', price: 700, units: 2, tasteShare: 0.22, plainShare: 0.45, premium: false,
    inputs: [{ family: 0, good: 0, per: 0.18 }] },
  { key: 'armor', svc: 'forge', price: 1500, units: 4, tasteShare: 0.18, plainShare: 0, premium: true,
    inputs: [{ family: 0, good: 0, per: 0.28 }, { family: 2, good: 8, per: 0.14 }] },
  { key: 'tincture', svc: 'alchemy', price: 420, units: 1, tasteShare: 0.30, plainShare: 0.55, premium: false,
    inputs: [{ family: 1, good: 4, per: 0.12 }, { family: 3, good: 12, per: 0.08 }] },
  { key: 'elixir', svc: 'alchemy', price: 900, units: 1, tasteShare: 0.30, plainShare: 0, premium: true,
    inputs: [{ family: 3, good: 12, per: 0.10 }, { family: 4, good: 16, per: 0.08 }] }
];

function finite(x, fallback = 0) {
  if (typeof x === 'boolean') return x ? 1 : 0;
  return typeof x === 'number' && Number.isFinite(x) ? x : fallback;
}

function clamp(x, lo, hi) {
  x = finite(x, lo);
  return x < lo ? lo : x > hi ? hi : x;
}

function clean(x) {
  return Number.isFinite(x) ? x : 0;
}

function goodPrice(good) {
  const g = Math.max(0, Math.floor(finite(good)));
  const family = Math.min(4, Math.floor(g / 4));
  const grade = ((g % 4) + 4) % 4;
  return FAMILY_PRICE[family] * GRADE_PRICE[grade];
}

function peopleClasses(people, uid) {
  const captain = people > 0 ? 1 : 0;
  const veterans = Math.max(0, Math.min(people - captain, 1 + (((uid % 2) + 2) % 2)));
  const novices = Math.max(0, people - captain - veterans);
  return { captain, veterans, novices };
}

function personalCost(team) {
  return team.captain * PERSONAL_COST.captain + team.veterans * PERSONAL_COST.veteran + team.novices * PERSONAL_COST.novice;
}

function repairWorksFor(people) {
  return Math.max(1, Math.ceil(Math.max(1, people) / 5));
}

function teamMandatory(team, prices) {
  const fieldDays = Math.max(0, team.cycle - team.townDays);
  const meal = finite(prices.meal, 2);
  const tavern = finite(prices.tavern, 3);
  const bed = finite(prices.bed, 2.5);
  const repairPrice = finite(prices.fix, 3) * 8;
  return fieldDays * team.people * meal
    + team.townDays * team.people * tavern
    + team.townDays * team.people * bed
    + personalCost(team)
    + repairWorksFor(team.people) * repairPrice;
}

function makeTeam(uid, people, cycle, townDays, phase, reserveMonths, prices) {
  const p = Math.max(1, Math.floor(finite(people, 5)));
  const c = peopleClasses(p, uid);
  const team = {
    uid,
    people: p,
    captain: c.captain,
    veterans: c.veterans,
    novices: c.novices,
    cycle: Math.max(1, Math.floor(finite(cycle, 30))),
    townDays: Math.max(0, Math.min(Math.floor(finite(townDays, 10)), Math.floor(finite(cycle, 30)))),
    phase: Math.floor(finite(phase, 0)),
    active: true,
    cash: 0,
    reserveNeed: 0,
    lossStreak: 0,
    prevUnservedRatio: 0,
    prevRepairShortfall: 0,
    revMonth: 0,
    expMonth: 0,
    townNightsMonth: 0,
    unservedBedsMonth: 0,
    innHighNights: 0,
    innSimpleNights: 0,
    townMealsMonth: 0,
    highProp: 0,
    zone: 1,
    hasHouse: false
  };
  team.reserveNeed = Math.max(0, finite(reserveMonths, 6)) * teamMandatory(team, prices) + WORKING_CAPITAL;
  team.cash = team.reserveNeed;
  return team;
}

function teamPresent(team, absDay) {
  const c = team.cycle;
  const pos = ((absDay - team.phase) % c + c) % c;
  return pos < team.townDays;
}

// Unified Ustye model. Every numeric flow is settled through the ledgers below;
// the plan object is only read and every mutable state is local to this call.
export function run(o, p) {
  o = o || {};
  p = p || {};
  const months = Math.max(1, Math.floor(finite(o.months, 240)));
  const seed = Math.floor(finite(o.seed, 1));
  const prices = p.prices || {};
  const services = Array.isArray(p.services) ? p.services.slice(0, 8) : [];
  const allNames = ['inn', 'tavern', 'forge', 'shop', 'depot', 'healer', 'mage', 'alchemy'];
  for (let i = services.length; i < 8; i++) services.push(allNames[i]);
  const idx = {};
  for (let i = 0; i < services.length; i++) if (idx[services[i]] === undefined) idx[services[i]] = i;
  const caps = services.map((id, i) => Math.max(1, finite(p.caps && p.caps[i], 1)));
  const initSites = services.map((id, i) => Math.max(0, Math.floor(finite(p.sites && p.sites[i], 0))));
  const feeRate = clamp(clamp(finite(prices.owner, 20), 0, 100) / 100 + clamp(finite(prices.guild, 10), 0, 100) / 100, 0, 1);
  const entryMult = Math.max(0, finite(o.entry, 1));
  const yieldScale = Math.max(0, finite(o.yieldScale, 1));
  const localMult = Math.max(0, finite(o.local, 1));
  const exportRate = Math.max(0, finite(o.exportRate, 0.6));
  const lag = Math.max(0, Math.floor(finite(o.lag, 2)));
  const discount = finite(o.discount, 0.7);
  const freight = finite(o.freight, 200);
  const sub = clamp(finite(o.sub, 0.35), 0, 1);
  const storeMonths = Math.max(0, finite(o.store, 3));
  const craftMult = Math.max(0, finite(o.craft, 1));
  const craftShare = craftMult > 0 ? 0.35 * Math.min(1, craftMult) : 0;
  const tasteOn = Math.max(0, finite(o.taste, 1)) > 0;
  const guestsMult = Math.max(0, finite(o.guests, 1));
  const dynamicOn = finite(o.dynamic, 1) !== 0;
  const split = finite(o.split, 0) !== 0 ? 1 : 0;
  const costMult = Math.max(0, finite(o.cost, 1));
  const delayMult = Math.max(0.01, finite(o.delay, 1));
  const reserveMonths = Math.max(0, finite(o.reserve, 6));
  const shockOn = finite(o.shock, 0) !== 0;
  const mealPrice = finite(prices.meal, 2);
  const tavernPrice = finite(prices.tavern, 3);
  const bedPrice = finite(prices.bed, 2.5);
  const roomPrice = finite(prices.room, 20);
  const repairPrice = finite(prices.fix, 3) * 8;
  const healPrice = finite(prices.heal, 20);
  const healHighPrice = Math.max(healPrice * 3, 60);
  const charmPrice = finite(prices.charm, 180);
  const enchantedPrice = finite(prices.enchanted, 960);
  const tavernHighPrice = Math.max(tavernPrice * 2 + 1, 7);

  const initialStaffTotal = initSites.reduce((a, b) => a + b, 0);
  const veins = (Array.isArray(p.veins) ? p.veins : []).map(v => {
    const cap = Math.max(0, finite(v.cap, 0));
    return {
      id: Math.max(0, Math.floor(finite(v.id, 0))),
      family: clamp(Math.floor(finite(v.family, 0)), 0, 4),
      good: Math.max(0, Math.floor(finite(v.good, 0))),
      zone: clamp(Math.floor(finite(v.zone, 0)), 0, 3),
      cap,
      growth: Math.max(0, finite(v.growth, 0)),
      stock: cap
    };
  });

  const sizes = Array.isArray(p.sizes) ? p.sizes : [5, 10, 5, 10, 5, 10, 5, 10, 5, 10];
  let nextUid = 0;
  let active = [];
  let startCash = 0;
  for (let i = 0; i < sizes.length; i++) {
    const uid = nextUid++;
    const people = Math.max(1, Math.floor(finite(sizes[i], i % 2 ? 10 : 5)));
    const cycle = [30, 45, 60][i % 3];
    const townDays = Math.round(cycle / 3);
    const phase = Math.floor(roll(seed, uid, 0, 52) * cycle);
    const team = makeTeam(uid, people, cycle, townDays, phase, reserveMonths, prices);
    startCash += team.reserveNeed;
    active.push(team);
  }
  let sharedCash = 0;
  if (split === 1) {
    for (const t of active) {
      sharedCash += t.cash;
      t.cash = 0;
    }
  }

  const biz = services.map((id, i) => {
    const meta = SERVICE_META[id] || { label: id, wage: 100, upkeep: 50, open: 400, upgrade: 150, premium: 800 };
    const sites = initSites[i];
    return {
      id, idx: i, meta, label: meta.label,
      sites, premium: 0, extraCap: 0,
      capacity: sites * caps[i], staff: sites,
      cash: 80 * sites, initialCash: 80 * sites,
      openCount: 0, closeCount: 0,
      project: null,
      needStreak: 0, highStreak: 0, lowStreak: 0, zeroStreak: 0,
      months: []
    };
  });

  let lots = [];
  let invQty = 0;
  let frozenCash = 0;
  let teamByUid = new Map();
  let entryAccum = 0;
  const historyNet = [];
  const historyRation = [];
  const beforeHistory = [];
  const monthly = [];
  const storyEvents = [];

  let harvestedTotal = 0;
  let rawTotal = 0;
  let inputsTotal = 0;
  let exportedTotal = 0;
  let wastedTotal = 0;
  let localCashTotal = 0;
  let exportCashTotal = 0;
  let merchantNetTotal = 0;
  let feesTotal = 0;
  let expensesTotal = 0;
  let entrantCashTotal = 0;
  let stockError = 0;
  let cashError = 0;
  let businessError = 0;
  let capHits = 0;
  let prevEndCash = startCash;
  let prevInventory = 0;
  let localCashMonth = 0;
  let exportCashMonth = 0;
  let sharedRevMonth = 0;
  let feesMonth = 0;
  let harvestedMonth = 0;
  let rawMonth = 0;
  let inputsMonth = 0;
  let exportsMonth = 0;
  let wastedMonth = 0;
  let peakBedsMonth = 0;
  let enteredMonth = 0;
  let exitedMonth = 0;
  let totalServiceRecordsLast = null;
  let entrantCashMonth = 0;
  let expenseExtraMonth = 0;
  let fieldFoodMonth = 0;

  function addLot(owner, good, family, qty) {
    if (!(qty > 1e-12)) return;
    lots.push({ owner, good, family, qty, age: 0 });
    invQty += qty;
  }

  function consumeQty(lot, qty) {
    const q = Math.min(lot.qty, Math.max(0, qty));
    if (q > 0) {
      lot.qty -= q;
      invQty -= q;
    }
    return q;
  }

  function rawAvail(good, family, want, subRate) {
    if (!(want > 0)) return 0;
    let target = 0;
    let other = 0;
    for (let i = 0; i < lots.length; i++) {
      const lot = lots[i];
      if (lot.family !== family || !(lot.qty > 0)) continue;
      if (lot.good === good) target += lot.qty;
      else other += lot.qty;
    }
    const rest = Math.max(0, want - target);
    return Math.min(want, target + Math.min(other, rest * clamp(subRate, 0, 1)));
  }

  // Takes a target good first; only the sub share of an unfilled order may use
  // another good of the same family. No good is paid for twice.
  function takeRaw(good, family, want, subRate, maxQty, maxGross) {
    const qtyCap = maxQty === undefined ? want : Math.max(0, Math.min(want, maxQty));
    const budgetCap = maxGross === undefined ? Infinity : Math.max(0, maxGross);
    let remaining = Math.max(0, qtyCap);
    let gross = 0;
    const flows = {};
    let taken = 0;
    function pull(predicate, allow) {
      let used = 0;
      for (let i = 0; i < lots.length && remaining > 1e-12 && used < allow - 1e-12; i++) {
        const lot = lots[i];
        if (!(lot.qty > 1e-12) || !predicate(lot)) continue;
        const price = goodPrice(lot.good);
        let q = Math.min(lot.qty, remaining, allow - used);
        const room = budgetCap - gross;
        if (room <= 1e-12) break;
        q = Math.min(q, room / price);
        if (!(q > 1e-12)) continue;
        const got = consumeQty(lot, q);
        gross += got * price;
        flows[lot.owner] = finite(flows[lot.owner], 0) + got * price;
        taken += got;
        remaining -= got;
        used += got;
      }
      return used;
    }
    pull(lot => lot.good === good, remaining);
    if (remaining > 1e-12 && subRate > 0) pull(lot => lot.family === family && lot.good !== good, remaining * clamp(subRate, 0, 1));
    return { qty: taken, gross, flows };
  }

  function removeFamilyQty(family, wantQty) {
    let remaining = Math.max(0, wantQty);
    let removed = 0;
    const flowsQty = {};
    for (let i = 0; i < lots.length && remaining > 1e-12; i++) {
      const lot = lots[i];
      if (lot.family !== family || !(lot.qty > 1e-12)) continue;
      const got = consumeQty(lot, remaining);
      remaining -= got;
      removed += got;
      flowsQty[lot.owner] = finite(flowsQty[lot.owner], 0) + got;
    }
    return { qty: removed, flowsQty };
  }

  function creditLocal(flows, gross) {
    if (!(gross > 0)) return 0;
    const net = gross * (1 - feeRate);
    localCashMonth += gross;
    localCashTotal += gross;
    feesMonth += gross * feeRate;
    feesTotal += gross * feeRate;
    if (split === 1) {
      sharedRevMonth += net;
    } else {
      for (const key of Object.keys(flows)) {
        const share = finite(flows[key], 0) * (1 - feeRate);
        const team = teamByUid.get(Number(key));
        if (team) team.revMonth += share;
        else frozenCash += share;
      }
    }
    return net;
  }

  function creditExport(flowsQty, pricePerLot, netPerLot, marginPerLot) {
    let qty = 0;
    for (const key of Object.keys(flowsQty)) qty += finite(flowsQty[key], 0);
    if (!(qty > 0)) return;
    const gross = qty * pricePerLot;
    const net = qty * netPerLot;
    exportCashMonth += gross;
    exportCashTotal += gross;
    feesMonth += gross * feeRate;
    feesTotal += gross * feeRate;
    merchantNetTotal += qty * marginPerLot;
    if (split === 1) {
      sharedRevMonth += net;
    } else {
      for (const key of Object.keys(flowsQty)) {
        const share = finite(flowsQty[key], 0) * netPerLot;
        const team = teamByUid.get(Number(key));
        if (team) team.revMonth += share;
        else frozenCash += share;
      }
    }
  }

  function recalcBiz(st) {
    st.sites = Math.max(0, Math.floor(finite(st.sites, 0)));
    st.premium = clamp(Math.floor(finite(st.premium, 0)), 0, st.sites);
    st.extraCap = Math.max(0, Math.round(finite(st.extraCap, 0)));
    if (st.sites <= 0) {
      st.sites = 0;
      st.premium = 0;
      st.extraCap = 0;
      st.capacity = 0;
      st.staff = 0;
      return;
    }
    const maxExtra = Math.max(0, Math.floor(0.8 * st.sites * caps[st.idx] + 1e-9));
    if (st.extraCap > maxExtra) st.extraCap = maxExtra;
    st.capacity = st.sites * caps[st.idx] + st.extraCap;
    st.staff = Math.max(0, Math.ceil(st.capacity / caps[st.idx] - 1e-9));
  }

  for (const st of biz) recalcBiz(st);
  const upgradeStep = i => Math.max(1, Math.round(caps[i] * 0.35));

  let lastRecords = null;
  const storyWanted = seed === 1847 && (o.tag === undefined || o.tag === null || o.tag === 'main' || o.tag === 'base' || o.tag === 'boom');

  for (let month = 1; month <= months; month++) {
    localCashMonth = 0;
    exportCashMonth = 0;
    sharedRevMonth = 0;
    feesMonth = 0;
    harvestedMonth = 0;
    rawMonth = 0;
    inputsMonth = 0;
    exportsMonth = 0;
    wastedMonth = 0;
    peakBedsMonth = 0;
    enteredMonth = 0;
    exitedMonth = 0;
    expenseExtraMonth = 0;
    entrantCashMonth = 0;
    fieldFoodMonth = 0;

    const sWant = services.map(() => 0);
    const sServed = services.map(() => 0);
    const sHigh = services.map(() => 0);
    const sHighServed = services.map(() => 0);
    const sRev = services.map(() => 0);
    const sOp = services.map(() => 0);
    const sCapex = services.map(() => 0);
    let recipeActual = RECIPES.map(() => 0);
    let shopRawMargin = 0;
    let shopCommission = 0;
    let actualFinishedUnitsShop = 0;
    let actualRawLotsShop = 0;
    let desiredRawLotsShop = 0;
    let desiredFinishedUnitsShop = 0;

    const staffTotalNow = biz.reduce((sum, st) => sum + st.staff, 0);
    const residents = Math.max(BASE_RESIDENTS, Math.min(
      BASE_RESIDENTS + 22,
      BASE_RESIDENTS + Math.floor(Math.max(0, staffTotalNow - initialStaffTotal) / 6)
    ));
    const seasonDemand = 1 + 0.06 * Math.sin((month + 2) * Math.PI / 6);

    // Delayed news about earnings, paid field rations and services determine entry.
    let serviceFactor = 0;
    const anySites = biz.some(st => st.sites > 0);
    if (anySites) {
      let ratioSum = 0;
      let ratioN = 0;
      if (lastRecords) {
        for (const rec of lastRecords) {
          if (rec.want > 1e-9) {
            ratioSum += clamp(rec.served / rec.want, 0, 1);
            ratioN++;
          }
        }
      }
      serviceFactor = ratioN > 0 ? 0.35 + 0.65 * (ratioSum / ratioN) : 0.35;
    }
    if (historyNet.length >= 2 && entryMult > 0) {
      const lastIdx = historyNet.length - 1;
      const firstIdx = Math.max(0, lastIdx - 2);
      let sumNet = 0;
      let sumRation = 0;
      let count = 0;
      for (let k = firstIdx; k < lastIdx; k++) {
        sumNet += finite(historyNet[k], 0);
        sumRation += finite(historyRation[k], 0);
        count++;
      }
      const observed = count > 0 ? sumNet / count : 0;
      const ration = count > 0 ? sumRation / count : 0;
      const surface = finite(prices.year, 1000) / 12;
      const attractiveness = observed + ration - surface;
      if (attractiveness > 0 && serviceFactor > 0) {
        const competition = 1 / (1 + active.length / 30);
        entryAccum += entryMult * ENTRY_RATE * attractiveness * competition * serviceFactor;
        if (entryAccum > 8) entryAccum = 8;
      }
    }
    while (entryAccum >= 1) {
      if (active.length >= MAX_TEAMS) {
        capHits += Math.floor(entryAccum);
        entryAccum = 0;
        break;
      }
      entryAccum -= 1;
      const uid = nextUid++;
      const people = 5 + Math.floor(roll(seed, uid, month, 51) * 6);
      const cycle = [30, 45, 60][Math.min(2, Math.floor(roll(seed, uid, month, 52) * 3))];
      const townDays = Math.round(cycle / 3);
      const phase = Math.floor(roll(seed, uid, month, 53) * cycle);
      const team = makeTeam(uid, people, cycle, townDays, phase, reserveMonths, prices);
      if (split === 1) {
        sharedCash += team.cash;
        team.cash = 0;
      } else {
        team.cash = team.reserveNeed;
      }
      entrantCashTotal += team.reserveNeed;
      entrantCashMonth += team.reserveNeed;
      enteredMonth++;
      active.push(team);
    }
    teamByUid = new Map(active.map(t => [t.uid, t]));

    let totalPeopleNow = 0;
    for (const t of active) totalPeopleNow += t.people;
    for (const t of active) {
      t.revMonth = 0;
      t.expMonth = 0;
      t.townNightsMonth = 0;
      t.unservedBedsMonth = 0;
      t.innHighNights = 0;
      t.innSimpleNights = 0;
      t.townMealsMonth = 0;
      t.hasHouse = false;
      t.monthTownDays = 0;
      t.zone = 1;
      t._days = [];
      const equity = split === 0 ? t.cash : (totalPeopleNow > 0 ? sharedCash * t.people / totalPeopleNow : 0);
      const wealth = equity > 0 ? clamp(0.15 + 1.15 * equity / Math.max(1, t.reserveNeed), 0.1, 1.4) : 0.1;
      const baseHigh = 0.08 + 0.015 * Math.max(0, t.people - 5);
      t.highProp = tasteOn && equity > 0 ? clamp(baseHigh * wealth, 0, 0.8) : 0;
    }

    // Each group is in town in a contiguous block of its own cycle; the other
    // days are spent in the field. This preserves group returns and nightly peaks.
    const presentByDay = Array.from({ length: 30 }, () => []);
    for (const t of active) {
      for (let d = 0; d < 30; d++) {
        if (teamPresent(t, (month - 1) * 30 + d)) {
          t._days.push(d);
          presentByDay[d].push(t);
        }
      }
      t.monthTownDays = t._days.length;
      t.townNightsMonth = t._days.length;
    }

    // Extraction: full veins are used in deterministic hashed order.
    for (const t of active) {
      const fieldDays = 30 - t._days.length;
      const skill = 1 + 0.02 * t.veterans;
      const restF = Math.max(0.72, 1 - 0.25 * clamp(t.prevUnservedRatio, 0, 1));
      const repairF = Math.max(0.85, 1 - 0.12 * clamp(t.prevRepairShortfall, 0, 1));
      const baseRequest = fieldDays * t.people * BASE_YIELD_PER_PERSON_DAY * yieldScale * skill * restF * repairF;
      let best = null;
      if (veins.length > 0 && fieldDays > 0 && baseRequest > 0) {
        const offset = Math.floor(roll(seed, t.uid, month, 41) * veins.length);
        let bestScore = -1;
        for (let k = 0; k < Math.min(8, veins.length); k++) {
          const vi = (offset + k * 13 + t.uid) % veins.length;
          const v = veins[vi];
          if (!(v.stock > 1e-12)) continue;
          const seasonY = 1 + 0.10 * Math.sin((month + 2 * v.family) * Math.PI / 6);
          const route = 1 + 0.12 * v.zone;
          const request = baseRequest * route * seasonY;
          const score = Math.min(v.stock, request);
          if (score > bestScore + 1e-12) {
            bestScore = score;
            best = { v, request };
          }
        }
      }
      t.expMonth += fieldDays * t.people * mealPrice;
      fieldFoodMonth += fieldDays * t.people * mealPrice;
      t.zone = best ? best.v.zone : 1;
      t.expMonth += fieldDays * t.people * (0.5 + 0.1 * t.zone);
      t.expMonth += personalCost(t);
      if (best) {
        const qty = Math.min(best.v.stock, best.request);
        if (qty > 1e-12) {
          best.v.stock -= qty;
          addLot(split === 1 ? -1 : t.uid, best.v.good, best.v.family, qty);
          harvestedMonth += qty;
          harvestedTotal += qty;
        }
      }
    }
    for (const v of veins) v.stock = Math.min(v.cap, Math.max(0, v.stock) + v.growth);

    const innI = idx.inn;
    const tavernI = idx.tavern;
    const forgeI = idx.forge;
    const shopI = idx.shop;
    const depotI = idx.depot;
    const healerI = idx.healer;
    const mageI = idx.mage;
    const alchI = idx.alchemy;

    // External guests stay for several nights at hashed phases; they are not residents.
    let guestCount = 0;
    const guestNights = new Array(30).fill(0);
    const guestHighNights = new Array(30).fill(0);
    if (guestsMult > 0) {
      const seasonGuest = 1 + 0.12 * Math.sin((month + 4) * Math.PI / 6);
      guestCount = Math.max(0, Math.round(6 * guestsMult * seasonGuest * (0.8 + 0.4 * roll(seed, 7000, month, 80))));
      for (let g = 0; g < guestCount; g++) {
        const stay = 4 + Math.floor(roll(seed, 7000 + g, month, 81) * 8);
        const start = Math.floor(roll(seed, 7000 + g, month, 82) * 30);
        const isHigh = tasteOn && roll(seed, 7000 + g, month, 83) < 0.55;
        for (let k = 0; k < stay; k++) {
          const d = (start + k) % 30;
          guestNights[d] += 1;
          if (isHigh) guestHighNights[d] += 1;
        }
      }
    }
    let totalGuestNights = 0;
    let totalGuestHighNights = 0;
    for (let d = 0; d < 30; d++) {
      totalGuestNights += guestNights[d];
      totalGuestHighNights += guestHighNights[d];
    }

    // Rented houses: a group takes one house for all of its people if the saved
    // inn bill exceeds the lease; only a few houses exist and they are scarce.
    const houseCandidates = [];
    for (const t of active) {
      const saved = t.people * t.monthTownDays * bedPrice;
      if (t.people <= HOUSE_CAPACITY && saved > HOUSE_RENT + 1e-9) houseCandidates.push({ t, net: saved - HOUSE_RENT });
    }
    houseCandidates.sort((a, b) => b.net - a.net || a.t.uid - b.t.uid);
    for (let i = 0; i < Math.min(MAX_RENT_HOUSES, houseCandidates.length); i++) {
      const t = houseCandidates[i].t;
      t.hasHouse = true;
      t.expMonth += HOUSE_RENT;
    }

    const shopCap = shopI !== undefined ? biz[shopI].capacity : 0;
    const localBudget = Math.max(0, BASE_LOCAL_BUDGET * localMult * (residents / BASE_RESIDENTS) * seasonDemand);
    const craftBudget = localBudget * craftShare;
    const rawBudget = Math.max(0, localBudget - craftBudget);
    const craftOn = craftMult > 0 && craftBudget > 0 && localMult > 0;
    const desiredRecipeQty = RECIPES.map(rec => {
      const share = tasteOn ? rec.tasteShare : rec.plainShare;
      return craftOn ? craftBudget * share / rec.price : 0;
    });
    desiredFinishedUnitsShop = 0;
    for (let ri = 0; ri < RECIPES.length; ri++) desiredFinishedUnitsShop += desiredRecipeQty[ri] * SHOP_UNITS_PER_ORDER;
    const shopFactor = desiredFinishedUnitsShop > 0 ? (shopCap > 0 ? Math.min(1, shopCap / desiredFinishedUnitsShop) : 0) : 1;
    const recipePlanQty = desiredRecipeQty.map(q => q * shopFactor);
    let forgeCapLeft = forgeI !== undefined ? biz[forgeI].capacity : 0;
    let alchCapLeft = alchI !== undefined ? biz[alchI].capacity : 0;
    let desiredForgeWorks = 0;
    let desiredAlchOrders = 0;

    // Recipes: raw inputs are bought once from their owners, then the finished
    // order is paid by the local customer. Output is limited by capacity and stock.
    for (let ri = 0; ri < RECIPES.length; ri++) {
      const rec = RECIPES[ri];
      const rIdx = idx[rec.svc];
      if (rIdx === undefined) continue;
      if (rec.svc === 'forge') desiredForgeWorks += desiredRecipeQty[ri] * rec.units;
      if (rec.svc === 'alchemy') desiredAlchOrders += desiredRecipeQty[ri];
      let q = recipePlanQty[ri];
      const capLeft = rec.svc === 'forge' ? forgeCapLeft : alchCapLeft;
      q = Math.min(q, capLeft / rec.units);
      if (!(q > 1e-12)) continue;
      for (const inp of rec.inputs) {
        const need = q * inp.per;
        const avail = rawAvail(inp.good, inp.family, need, sub);
        q = Math.min(q, avail / inp.per);
      }
      if (!(q > 1e-12)) continue;
      let actualQ = q;
      for (const inp of rec.inputs) {
        const need = q * inp.per;
        if (!(need > 1e-12)) continue;
        const res = takeRaw(inp.good, inp.family, need, sub, need);
        actualQ = Math.min(actualQ, res.qty / inp.per);
        if (res.qty > 0) {
          inputsMonth += res.qty;
          inputsTotal += res.qty;
          sOp[rIdx] += res.gross;
          creditLocal(res.flows, res.gross);
        }
      }
      if (!(actualQ > 1e-12)) continue;
      recipeActual[ri] = actualQ;
      const revenue = actualQ * rec.price;
      sRev[rIdx] += revenue;
      const commission = revenue * SHOP_COMMISSION;
      shopCommission += commission;
      sOp[rIdx] += commission;
      if (shopI !== undefined) sRev[shopI] += commission;
      actualFinishedUnitsShop += actualQ * SHOP_UNITS_PER_ORDER;
      if (rec.svc === 'forge') forgeCapLeft = Math.max(0, forgeCapLeft - actualQ * rec.units);
      else alchCapLeft = Math.max(0, alchCapLeft - actualQ);
    }

    // Tavern: town meals, paid field rations and guest meals are kept apart.
    const teamMeals = active.map(t => t.monthTownDays * t.people);
    let teamMealsTotal = 0;
    for (const x of teamMeals) teamMealsTotal += x;
    const residentMeals = residents * 30 * 0.15 * seasonDemand;
    const tavernDemand = teamMealsTotal + totalGuestNights + residentMeals;
    let tavernHighWant = 0;
    const teamHighMeals = active.map(() => 0);
    const tavernHighAllowed = tasteOn && craftOn && localMult > 0;
    if (tavernHighAllowed) {
      for (let i = 0; i < active.length; i++) {
        const hi = teamMeals[i] * clamp(active[i].highProp * 0.8, 0, 0.6);
        teamHighMeals[i] = hi;
        tavernHighWant += hi;
      }
      tavernHighWant += totalGuestHighNights + residentMeals * 0.06;
    }
    let tavernCap = tavernI !== undefined ? biz[tavernI].capacity : 0;
    let tavernOrdCap = 0;
    let tavernPremiumCap = 0;
    if (tavernI !== undefined) {
      const tstate = biz[tavernI];
      tavernPremiumCap = tstate.premium * caps[tavernI];
      tavernOrdCap = (tstate.sites - tstate.premium) * caps[tavernI] + tstate.extraCap;
    }
    const tavernHighCap = tavernHighAllowed && tavernI !== undefined
      ? Math.min(tavernCap, tavernPremiumCap + HIGH_ORDINARY_SHARE * tavernOrdCap)
      : 0;
    const tavernServed = tavernI !== undefined ? Math.min(tavernDemand, tavernCap) : 0;
    let tavernHighServed = tavernHighAllowed ? Math.min(tavernHighWant, tavernHighCap, tavernServed) : 0;
    let tavernIngredientGross = 0;
    if (tavernHighServed > 1e-12 && tavernI !== undefined) {
      const need = tavernHighServed * TAVERN_INGREDIENT_PER_HIGH;
      const avail = rawAvail(8, 2, need, sub);
      const toTake = Math.min(need, avail);
      if (toTake > 1e-12) {
        const res = takeRaw(8, 2, toTake, sub, toTake);
        tavernHighServed = Math.min(tavernHighServed, res.qty / TAVERN_INGREDIENT_PER_HIGH);
        if (res.qty > 0) {
          inputsMonth += res.qty;
          inputsTotal += res.qty;
          tavernIngredientGross += res.gross;
          sOp[tavernI] += res.gross;
          creditLocal(res.flows, res.gross);
        }
      } else {
        tavernHighServed = 0;
      }
    } else {
      tavernHighServed = 0;
    }
    const tavernSimpleServed = Math.max(0, tavernServed - tavernHighServed);
    const tavernRemainDemand = Math.max(0, tavernDemand - tavernHighServed);
    const tavernRevenue = tavernHighServed * tavernHighPrice + tavernSimpleServed * tavernPrice;
    if (tavernI !== undefined) {
      sWant[tavernI] += tavernDemand;
      sServed[tavernI] += tavernServed;
      sHigh[tavernI] += tavernHighWant;
      sHighServed[tavernI] += tavernHighServed;
      sRev[tavernI] += tavernRevenue;
      for (let i = 0; i < active.length; i++) {
        const t = active[i];
        const hi = tavernHighWant > 0 ? tavernHighServed * teamHighMeals[i] / tavernHighWant : 0;
        const rem = Math.max(0, teamMeals[i] - hi);
        const simple = tavernRemainDemand > 0 ? tavernSimpleServed * rem / tavernRemainDemand : 0;
        const served = Math.min(teamMeals[i], hi + simple);
        const fallback = Math.max(0, teamMeals[i] - served);
        t.expMonth += hi * tavernHighPrice + Math.max(0, served - hi) * tavernPrice + fallback * mealPrice;
        t.townMealsMonth = teamMeals[i];
      }
    } else {
      for (let i = 0; i < active.length; i++) {
        active[i].expMonth += teamMeals[i] * mealPrice;
        active[i].townMealsMonth = teamMeals[i];
      }
    }

    // Direct local demand for raw goods. The shop first allocates units to
    // finished orders and only the rest to raw lots; target goods rotate by month.
    let shopRawCapUnits = Math.max(0, shopCap - actualFinishedUnitsShop);
    if (shopI !== undefined) {
      for (let f = 0; f < 5; f++) {
        const familyBudget = rawBudget * RAW_FAMILY_SHARE[f];
        if (!(familyBudget > 1e-12)) continue;
        const shift = ((month + f * 2) % 4 + 4) % 4;
        for (let j = 0; j < 4; j++) {
          const good = f * 4 + j;
          const weight = RAW_GOOD_WEIGHTS[(j + shift) % 4];
          const slotBudget = familyBudget * weight;
          const retailPrice = goodPrice(good) * (1 + SHOP_MARGIN);
          if (!(slotBudget > 1e-12) || !(retailPrice > 0)) continue;
          const desiredQty = slotBudget / retailPrice;
          desiredRawLotsShop += desiredQty;
          if (!(shopRawCapUnits > 1e-12) || !(desiredQty > 1e-12)) continue;
          const limitByShop = shopRawCapUnits / SHOP_UNITS_PER_LOT;
          const limitQty = Math.min(desiredQty, limitByShop);
          const res = takeRaw(good, f, limitQty, sub, limitQty, slotBudget / (1 + SHOP_MARGIN));
          if (res.qty > 1e-12) {
            shopRawCapUnits = Math.max(0, shopRawCapUnits - res.qty * SHOP_UNITS_PER_LOT);
            actualRawLotsShop += res.qty;
            rawMonth += res.qty;
            rawTotal += res.qty;
            shopRawMargin += res.gross * SHOP_MARGIN;
            creditLocal(res.flows, res.gross);
          }
        }
      }
      sWant[shopI] += desiredRawLotsShop * SHOP_UNITS_PER_LOT + desiredFinishedUnitsShop;
      sServed[shopI] += actualRawLotsShop * SHOP_UNITS_PER_LOT + actualFinishedUnitsShop;
      sHigh[shopI] += tasteOn ? desiredFinishedUnitsShop : 0;
      sHighServed[shopI] += tasteOn ? actualFinishedUnitsShop : 0;
      sRev[shopI] += shopRawMargin;
    }

    // Forge repairs after finished orders; the rest of the capacity is available
    // for maintenance. Unserved maintenance becomes a productivity shortfall.
    let actualForgeCraftWorks = 0;
    let actualAlchOrders = 0;
    let desiredElixirOrders = 0;
    for (let ri = 0; ri < RECIPES.length; ri++) {
      const rec = RECIPES[ri];
      if (rec.svc === 'forge') actualForgeCraftWorks += recipeActual[ri] * rec.units;
      if (rec.svc === 'alchemy') {
        actualAlchOrders += recipeActual[ri];
        if (rec.key === 'elixir') desiredElixirOrders += desiredRecipeQty[ri];
      }
    }
    if (forgeI !== undefined) {
      const totalRepairReq = active.reduce((sum, t) => sum + repairWorksFor(t.people), 0);
      const servedRepairWorks = Math.min(totalRepairReq, Math.max(0, biz[forgeI].capacity - actualForgeCraftWorks));
      const factor = totalRepairReq > 0 ? servedRepairWorks / totalRepairReq : 0;
      for (const t of active) {
        const req = repairWorksFor(t.people);
        const served = req * factor;
        t.expMonth += served * repairPrice;
        t.nextRepairShortfall = req > 0 ? Math.max(0, (req - served) / req) : 0;
      }
      sWant[forgeI] += totalRepairReq + desiredForgeWorks;
      sServed[forgeI] += servedRepairWorks + actualForgeCraftWorks;
      sHigh[forgeI] += tasteOn ? desiredForgeWorks : 0;
      sHighServed[forgeI] += tasteOn ? actualForgeCraftWorks : 0;
      sRev[forgeI] += servedRepairWorks * repairPrice;
    } else {
      for (const t of active) t.nextRepairShortfall = 1;
    }
    if (alchI !== undefined) {
      sWant[alchI] += desiredAlchOrders;
      sServed[alchI] += actualAlchOrders;
      sHigh[alchI] += tasteOn ? desiredElixirOrders : 0;
      let actualElixir = 0;
      for (let ri = 0; ri < RECIPES.length; ri++) if (RECIPES[ri].key === 'elixir') actualElixir = recipeActual[ri];
      sHighServed[alchI] = tasteOn ? actualElixir : 0;
    }

    // Inn: nightly allocation preserves peak demand, group phases and guest stays.
    let innCap = innI !== undefined ? biz[innI].capacity : 0;
    let innOrdCap = 0;
    let innPremiumCap = 0;
    if (innI !== undefined) {
      const istate = biz[innI];
      innPremiumCap = istate.premium * caps[innI];
      innOrdCap = (istate.sites - istate.premium) * caps[innI] + istate.extraCap;
    }
    const innHighCap = innI !== undefined && tasteOn
      ? Math.min(innCap, innPremiumCap + INN_HIGH_ORDINARY_SHARE * innOrdCap)
      : 0;
    let innWantSec = 0;
    let innServedSec = 0;
    let innHighWantSec = 0;
    let innHighServedSec = 0;
    for (let d = 0; d < 30; d++) {
      const innTeams = [];
      let seekerDemand = 0;
      let seekerHigh = 0;
      for (const t of presentByDay[d]) {
        if (t.hasHouse) continue;
        const h = tasteOn ? t.people * t.highProp : 0;
        innTeams.push({ t, high: h });
        seekerDemand += t.people;
        seekerHigh += h;
      }
      const guestDemand = guestNights[d];
      const guestHigh = tasteOn ? Math.min(guestDemand, guestHighNights[d]) : 0;
      const demand = seekerDemand + guestDemand;
      if (demand > peakBedsMonth) peakBedsMonth = demand;
      const high = Math.min(demand, seekerHigh + guestHigh);
      const capacity = innCap;
      const highCapacity = innHighCap;
      const highGuestServed = Math.min(guestHigh, highCapacity, capacity);
      const highSeekerServed = Math.min(seekerHigh, Math.max(0, Math.min(highCapacity, capacity) - highGuestServed));
      const highServedNight = highGuestServed + highSeekerServed;
      let capLeft = Math.max(0, capacity - highServedNight);
      const simpleGuest = Math.max(0, guestDemand - highGuestServed);
      const simpleGuestServed = Math.min(simpleGuest, capLeft);
      capLeft = Math.max(0, capLeft - simpleGuestServed);
      const simpleSeekerDemand = Math.max(0, seekerDemand - highSeekerServed);
      const simpleSeekerServed = Math.min(simpleSeekerDemand, capLeft);
      const servedNight = highServedNight + simpleGuestServed + simpleSeekerServed;
      innWantSec += demand;
      innServedSec += servedNight;
      innHighWantSec += high;
      innHighServedSec += highServedNight;
      const sumSeekerRemain = Math.max(0, seekerDemand - highSeekerServed);
      for (const item of innTeams) {
        const t = item.t;
        const hs = seekerHigh > 0 ? highSeekerServed * item.high / seekerHigh : 0;
        const rem = Math.max(0, t.people - hs);
        const ss = sumSeekerRemain > 0 ? simpleSeekerServed * rem / sumSeekerRemain : 0;
        const served = Math.min(t.people, hs + ss);
        const unserved = Math.max(0, t.people - served);
        t.expMonth += hs * roomPrice + Math.max(0, served - hs) * bedPrice;
        t.unservedBedsMonth += unserved;
        t.innHighNights += hs;
        t.innSimpleNights += Math.max(0, served - hs);
      }
      if (innI !== undefined) {
        sRev[innI] += highServedNight * roomPrice + Math.max(0, servedNight - highServedNight) * bedPrice;
      }
    }
    if (innI !== undefined) {
      sWant[innI] += innWantSec;
      sServed[innI] += innServedSec;
      sHigh[innI] += innHighWantSec;
      sHighServed[innI] += innHighServedSec;
    }

    // Healer: resident and guest demand plus team requests, with paid replacement.
    const healerCap = healerI !== undefined ? biz[healerI].capacity : 0;
    let healerOrdCap = 0;
    let healerPremiumCap = 0;
    if (healerI !== undefined) {
      healerPremiumCap = biz[healerI].premium * caps[healerI];
      healerOrdCap = (biz[healerI].sites - biz[healerI].premium) * caps[healerI] + biz[healerI].extraCap;
    }
    const healerHighCap = healerI !== undefined && tasteOn
      ? Math.min(healerCap, healerPremiumCap + HIGH_ORDINARY_SHARE * healerOrdCap)
      : 0;
    const extHealSimple = residents * 0.10 + guestCount * 0.22;
    const extHealHigh = tasteOn ? residents * 0.02 + guestCount * 0.32 : 0;
    const teamHealSimple = active.map(t => 0.15 + t.people * 0.04);
    const teamHealHigh = active.map(t => tasteOn ? t.people * t.highProp * 0.35 : 0);
    let healerSimpleWant = extHealSimple;
    let healerHighWant = extHealHigh;
    let teamHealSimpleTotal = 0;
    let teamHealHighTotal = 0;
    for (let i = 0; i < active.length; i++) {
      teamHealSimpleTotal += teamHealSimple[i];
      teamHealHighTotal += teamHealHigh[i];
    }
    healerSimpleWant += teamHealSimpleTotal;
    healerHighWant += teamHealHighTotal;
    const healerDemand = healerSimpleWant + healerHighWant;
    const healerServedTotal = healerI !== undefined ? Math.min(healerDemand, healerCap) : 0;
    const healerHighServed = healerI !== undefined && tasteOn ? Math.min(healerHighWant, healerHighCap, healerServedTotal) : 0;
    const healerSimpleServed = Math.max(0, healerServedTotal - healerHighServed);
    const healerRemainDemand = Math.max(0, healerDemand - healerHighServed);
    if (healerI !== undefined) {
      for (let i = 0; i < active.length; i++) {
        const t = active[i];
        const dTeam = teamHealSimple[i] + teamHealHigh[i];
        const hi = healerHighWant > 0 ? healerHighServed * teamHealHigh[i] / healerHighWant : 0;
        const rem = Math.max(0, dTeam - hi);
        const simple = healerRemainDemand > 0 ? healerSimpleServed * rem / healerRemainDemand : 0;
        const served = Math.min(dTeam, hi + simple);
        t.expMonth += hi * healHighPrice + Math.max(0, served - hi) * healPrice;
      }
      sWant[healerI] += healerDemand;
      sServed[healerI] += healerServedTotal;
      sHigh[healerI] += healerHighWant;
      sHighServed[healerI] += healerHighServed;
      sRev[healerI] += healerHighServed * healHighPrice + healerSimpleServed * healPrice;
    }

    // Mage: resident and especially guest orders for charms and enchanted work.
    const mageCap = mageI !== undefined ? biz[mageI].capacity : 0;
    let mageOrdCap = 0;
    let magePremiumCap = 0;
    if (mageI !== undefined) {
      magePremiumCap = biz[mageI].premium * caps[mageI];
      mageOrdCap = (biz[mageI].sites - biz[mageI].premium) * caps[mageI] + biz[mageI].extraCap;
    }
    const mageHighCap = mageI !== undefined && tasteOn
      ? Math.min(mageCap, magePremiumCap + HIGH_ORDINARY_SHARE * mageOrdCap)
      : 0;
    const mageSimpleWant = residents * 0.015 + guestCount * 0.55;
    const mageHighWant = tasteOn ? residents * 0.006 + guestCount * 0.25 : 0;
    const mageDemand = mageSimpleWant + mageHighWant;
    const mageServed = mageI !== undefined ? Math.min(mageDemand, mageCap) : 0;
    const mageHighServed = mageI !== undefined && tasteOn ? Math.min(mageHighWant, mageHighCap, mageServed) : 0;
    if (mageI !== undefined) {
      sWant[mageI] += mageDemand;
      sServed[mageI] += mageServed;
      sHigh[mageI] += mageHighWant;
      sHighServed[mageI] += mageHighServed;
      sRev[mageI] += mageHighServed * enchantedPrice + Math.max(0, mageServed - mageHighServed) * charmPrice;
    }

    // Export only after local trade. The lagged pool and the convoy limit bind.
    const beforeByFamily = [0, 0, 0, 0, 0];
    for (const lot of lots) {
      if (lot.qty > 0 && lot.family >= 0 && lot.family < 5) beforeByFamily[lot.family] += lot.qty;
    }
    beforeHistory[month] = beforeByFamily.slice();
    const surplusThisMonth = invQty;
    const grossPerLot = 2000 * discount;
    const netPerLot = grossPerLot * (1 - feeRate);
    const marginPerLot = 2000 - grossPerLot - freight;
    const limits = [0, 0, 0, 0, 0];
    let sumLimits = 0;
    if (exportRate > 0 && netPerLot > 0) {
      for (let f = 0; f < 5; f++) {
        const lagged = lag === 0 ? beforeByFamily[f] : (month - lag >= 1 && beforeHistory[month - lag] ? beforeHistory[month - lag][f] : 0);
        limits[f] = exportLimit({
          stock: beforeByFamily[f],
          capacity: CONVOY_CAPACITY,
          rate: exportRate,
          laggedStock: lagged,
          month,
          lag,
          discount,
          freight,
          shock: shockOn ? 1 : 0
        });
        sumLimits += limits[f];
      }
      if (sumLimits > CONVOY_CAPACITY && sumLimits > 0) {
        const scale = CONVOY_CAPACITY / sumLimits;
        for (let f = 0; f < 5; f++) limits[f] *= scale;
      }
      for (let f = 0; f < 5; f++) {
        if (!(limits[f] > 1e-12)) continue;
        const removed = removeFamilyQty(f, limits[f]);
        if (removed.qty > 1e-12) {
          exportsMonth += removed.qty;
          exportedTotal += removed.qty;
          creditExport(removed.flowsQty, grossPerLot, netPerLot, marginPerLot);
        }
      }
    }

    // Storage: the depot's physical capacity and shelf life limit carry-over.
    const depotCap = depotI !== undefined ? biz[depotI].capacity : 0;
    const leftoverBeforeStorage = invQty;
    const storageRequested = storeMonths > 0 ? leftoverBeforeStorage : 0;
    let storedQty = 0;
    const storageByOwner = {};
    if (storeMonths > 0 && leftoverBeforeStorage > 1e-12) {
      let capLeft = depotCap;
      for (const lot of lots) {
        if (!(lot.qty > 1e-12)) continue;
        if (capLeft <= 1e-12) {
          const waste = lot.qty;
          lot.qty = 0;
          invQty -= waste;
          wastedMonth += waste;
          wastedTotal += waste;
          continue;
        }
        const keep = Math.min(lot.qty, capLeft);
        const waste = lot.qty - keep;
        if (waste > 1e-12) {
          lot.qty -= waste;
          invQty -= waste;
          wastedMonth += waste;
          wastedTotal += waste;
        }
        storedQty += keep;
        storageByOwner[lot.owner] = finite(storageByOwner[lot.owner], 0) + keep;
        capLeft -= keep;
      }
    } else if (storeMonths <= 0 && leftoverBeforeStorage > 1e-12) {
      for (const lot of lots) {
        if (lot.qty > 1e-12) {
          wastedMonth += lot.qty;
          wastedTotal += lot.qty;
          invQty -= lot.qty;
          lot.qty = 0;
        }
      }
    }
    const storageRentTotal = storedQty * STORAGE_RENT;
    if (depotI !== undefined) {
      sWant[depotI] += storageRequested;
      sServed[depotI] += storedQty;
      sRev[depotI] += storageRentTotal;
    }
    if (storageRentTotal > 0) {
      if (split === 1) {
        if (totalPeopleNow > 0) {
          for (const t of active) t.expMonth += storageRentTotal * t.people / totalPeopleNow;
        } else {
          frozenCash -= storageRentTotal;
          expenseExtraMonth += storageRentTotal;
        }
      } else {
        for (const key of Object.keys(storageByOwner)) {
          const qty = finite(storageByOwner[key], 0);
          const team = teamByUid.get(Number(key));
          const charge = qty * STORAGE_RENT;
          if (team) team.expMonth += charge;
          else {
            frozenCash -= charge;
            expenseExtraMonth += charge;
          }
        }
      }
    }
    if (storeMonths > 0) {
      for (const lot of lots) {
        if (!(lot.qty > 1e-12)) continue;
        lot.age += 1;
        if (lot.age > storeMonths + 1e-9) {
          wastedMonth += lot.qty;
          wastedTotal += lot.qty;
          invQty -= lot.qty;
          lot.qty = 0;
        }
      }
    }
    lots = lots.filter(lot => lot.qty > 1e-12);

    // Team settlement, reserve test and whole-group exit with frozen balances.
    for (const t of active) {
      const denom = t.people * Math.max(1, t.townNightsMonth);
      t.prevUnservedRatio = clamp(t.unservedBedsMonth / Math.max(1, denom), 0, 1);
      t.prevRepairShortfall = clamp(finite(t.nextRepairShortfall, 0), 0, 1);
    }
    let teamExpenseSum = 0;
    for (const t of active) teamExpenseSum += t.expMonth;
    let expenseMonth = 0;
    if (split === 0) {
      for (const t of active) {
        const net = t.revMonth - t.expMonth;
        t.cash += net;
        t.lossStreak = net < -1e-9 ? t.lossStreak + 1 : 0;
      }
      expenseMonth = teamExpenseSum + expenseExtraMonth;
      const still = [];
      for (const t of active) {
        const shouldExit = t.cash < 0 || (t.lossStreak >= 6 && t.cash < 0.5 * t.reserveNeed);
        if (!shouldExit) {
          still.push(t);
          continue;
        }
        for (const lot of lots) {
          if (lot.owner === t.uid && lot.qty > 1e-12) {
            wastedMonth += lot.qty;
            wastedTotal += lot.qty;
            invQty -= lot.qty;
            lot.qty = 0;
          }
        }
        frozenCash += t.cash;
        t.cash = 0;
        t.active = false;
        exitedMonth++;
      }
      active = still;
    } else {
      const totalPeopleSettle = active.reduce((sum, t) => sum + t.people, 0);
      const totalExp = teamExpenseSum + expenseExtraMonth;
      const totalRev = sharedRevMonth;
      sharedCash += totalRev - totalExp;
      expenseMonth = totalExp;
      const perPerson = totalPeopleSettle > 0 ? (totalRev - totalExp) / totalPeopleSettle : 0;
      for (const t of active) {
        const net = perPerson * t.people;
        t.lossStreak = net < -1e-9 ? t.lossStreak + 1 : 0;
      }
      const sharedAtStart = sharedCash;
      const still = [];
      for (const t of active) {
        const equity = totalPeopleSettle > 0 ? sharedAtStart * t.people / totalPeopleSettle : 0;
        const shouldExit = sharedAtStart < 0 || (t.lossStreak >= 6 && equity < 0.5 * t.reserveNeed);
        if (!shouldExit) {
          still.push(t);
          continue;
        }
        const share = equity;
        sharedCash -= share;
        frozenCash += share;
        t.active = false;
        exitedMonth++;
      }
      active = still;
    }
    if (active.length === 0) {
      for (const lot of lots) {
        if (lot.qty > 1e-12) {
          wastedMonth += lot.qty;
          wastedTotal += lot.qty;
          invQty -= lot.qty;
          lot.qty = 0;
        }
      }
    }
    lots = lots.filter(lot => lot.qty > 1e-12);
    expensesTotal += expenseMonth;

    {
      const expectedInv = prevInventory + harvestedMonth - rawMonth - inputsMonth - exportsMonth - wastedMonth;
      stockError = Math.max(stockError, Math.abs(invQty - expectedInv));
      prevInventory = invQty;
    }
    const endCashNow = frozenCash + (split === 1 ? sharedCash : active.reduce((sum, t) => sum + t.cash, 0));
    const expectedEndCash = prevEndCash + entrantCashMonth + localCashMonth + exportCashMonth - feesMonth - expenseMonth;
    cashError = Math.max(cashError, Math.abs(endCashNow - expectedEndCash));
    prevEndCash = endCashNow;

    // Business operating accounts: wages and upkeep are fixed costs of the month
    // that has just been served. Only then do projects complete and new decisions start.
    const prevBizCash = biz.map(st => st.cash);
    const sProfit = services.map(() => 0);
    for (let i = 0; i < biz.length; i++) {
      const st = biz[i];
      sOp[i] += st.staff * st.meta.wage * costMult + st.sites * st.meta.upkeep * costMult;
      sProfit[i] = sRev[i] - sOp[i];
      st.cash += sProfit[i];
    }

    for (let i = 0; i < biz.length; i++) {
      const st = biz[i];
      if (!st.project) continue;
      st.project.left -= 1;
      if (st.project.left <= 0) {
        const pj = st.project;
        if (pj.type === 'upgrade') st.extraCap += upgradeStep(i);
        else if (pj.type === 'open') { st.sites += 1; st.openCount += 1; }
        else if (pj.type === 'premium') { st.sites += 1; st.premium += 1; st.openCount += 1; }
        else if (pj.type === 'convert') st.premium = Math.min(st.sites, st.premium + 1);
        recalcBiz(st);
        if (pj.event) {
          pj.event.doneMonth = month;
          pj.event.capAfter = st.capacity;
          pj.event.staffAfter = st.staff;
        }
        st.project = null;
      }
    }

    const beginProject = (st, i, type, reason) => {
      let cost = 0;
      let delay = 1;
      if (type === 'upgrade') {
        cost = st.meta.upgrade * costMult;
        delay = Math.round(delayMult);
      } else if (type === 'open') {
        cost = st.meta.open * costMult;
        delay = Math.round(2 * delayMult);
      } else if (type === 'premium') {
        cost = st.meta.premium * costMult;
        delay = Math.round(3 * delayMult);
      } else if (type === 'convert') {
        cost = st.meta.premium * costMult * 0.6;
        delay = Math.round(1.5 * delayMult);
      }
      cost = Math.max(0, finite(cost, 0));
      delay = Math.max(1, Math.round(finite(delay, 1)));
      if (st.project || st.cash < cost) return false;
      st.cash -= cost;
      sCapex[i] += cost;
      let ev = null;
      if (storyWanted) {
        const action = type === 'upgrade' ? 'улучшение имеющейся точки'
          : type === 'open' ? 'открытие новой точки'
          : type === 'premium' ? 'открытие дорогой отдельной точки'
          : 'перевод точки в дорогой класс';
        ev = {
          month, idx: i, service: st.label, type, action, cost, reason,
          delay, completeAt: month + delay, doneMonth: null, capAfter: null, staffAfter: null
        };
        storyEvents.push(ev);
      }
      st.project = { type, left: delay, event: ev };
      return true;
    };

    for (let i = 0; i < biz.length; i++) {
      const st = biz[i];
      const want = sWant[i];
      const served = sServed[i];
      const high = sHigh[i];
      const highServed = sHighServed[i];
      const profit = sProfit[i];
      const capUnits = st.id === 'inn' ? st.capacity * 30 : st.capacity;
      const util = capUnits > 0 ? served / capUnits : 0;
      const unmet = Math.max(0, want - served);
      const needNow = capUnits > 0 && want > 0 && unmet > Math.max(1, 0.05 * want) && util >= 0.80;
      const highNow = tasteOn && capUnits > 0 && high > 0
        && (high - highServed) >= Math.max(0.5, 0.20 * high)
        && high >= 0.10 * capUnits;
      const lowNow = st.sites > 0 && capUnits > 0 && served < 0.30 * capUnits && profit < -1e-9;
      st.needStreak = needNow ? st.needStreak + 1 : 0;
      st.highStreak = highNow ? st.highStreak + 1 : 0;
      st.lowStreak = lowNow ? st.lowStreak + 1 : 0;
      st.zeroStreak = st.sites === 0 && want > 1e-9 ? st.zeroStreak + 1 : 0;

      if (dynamicOn && !st.project) {
        if (st.lowStreak >= 8 && st.sites > 0) {
          const wasPremium = st.premium > 0;
          if (wasPremium) {
            st.premium -= 1;
            st.sites -= 1;
          } else {
            st.sites -= 1;
          }
          recalcBiz(st);
          st.closeCount += 1;
          if (storyWanted) {
            storyEvents.push({
              month, idx: i, service: st.label, type: 'close', action: 'закрытие точки',
              cost: 0, reason: `простой ${Math.round(util * 100)}% и убыток ${Math.round(profit)} восемь месяцев`,
              delay: 0, completeAt: month, doneMonth: month, capAfter: st.capacity, staffAfter: st.staff
            });
          }
          st.lowStreak = 0;
          st.needStreak = 0;
          st.zeroStreak = 0;
        } else if (st.sites === 0) {
          const openCost = st.meta.open * costMult;
          if (st.zeroStreak >= 3 && st.cash >= openCost) {
            if (beginProject(st, i, 'open', `спрос возобновился три месяца (${Math.round(want)} в месяц)`)) st.zeroStreak = 0;
          }
        } else if (!st.project) {
          let handled = false;
          if (st.highStreak >= 4) {
            const convertCost = st.meta.premium * costMult * 0.6;
            const premiumCost = st.meta.premium * costMult;
            const canConvert = st.premium < st.sites && st.cash >= convertCost && capUnits > 0 && served < 0.85 * capUnits;
            const canOpenPremium = st.premium < st.sites && st.cash >= premiumCost;
            if (canConvert) {
              if (beginProject(st, i, 'convert', `нехватка дорогих мест ${Math.round(highServed)} из ${Math.round(high)}; обычные места недогружены (${Math.round(util * 100)}%)`)) handled = true;
            } else if (canOpenPremium) {
              if (beginProject(st, i, 'premium', `нехватка дорогих мест ${Math.round(highServed)} из ${Math.round(high)} четыре месяца`)) handled = true;
            }
          }
          if (!handled && !st.project && st.needStreak >= 3) {
            const upgradeCost = st.meta.upgrade * costMult;
            const openCost = st.meta.open * costMult;
            const canUpgrade = st.cash >= upgradeCost && st.extraCap + upgradeStep(i) <= Math.max(0, Math.floor(0.8 * st.sites * caps[i] + 1e-9));
            const canOpen = st.cash >= openCost;
            const veryHigh = capUnits > 0 && want > 1.35 * capUnits && served >= 0.9 * capUnits;
            if (veryHigh && st.needStreak >= 4 && canOpen) {
              if (beginProject(st, i, 'open', `устойчивый дефицит ${Math.round(unmet)} из ${Math.round(want)}; загрузка ${Math.round(util * 100)}%`)) handled = true;
            } else if (canUpgrade) {
              if (beginProject(st, i, 'upgrade', `не обслужено ${Math.round(unmet)} из ${Math.round(want)} три месяца; загрузка ${Math.round(util * 100)}%`)) handled = true;
            } else if (canOpen && st.needStreak >= 5) {
              if (beginProject(st, i, 'open', `устойчивый дефицит ${Math.round(unmet)} из ${Math.round(want)} пять месяцев`)) handled = true;
            }
          }
        }
      }
    }

    const currentRecords = [];
    for (let i = 0; i < biz.length; i++) {
      const st = biz[i];
      const rec = {
        month,
        want: clean(sWant[i]),
        served: clean(sServed[i]),
        high: clean(sHigh[i]),
        highServed: clean(sHighServed[i]),
        profit: clean(sProfit[i]),
        revenue: clean(sRev[i]),
        opCost: clean(sOp[i]),
        capex: clean(sCapex[i]),
        cashAfter: clean(st.cash),
        count: st.sites,
        premium: st.premium,
        staff: st.staff,
        capacity: st.capacity,
        open: st.openCount,
        close: st.closeCount
      };
      st.months.push(rec);
      currentRecords.push({ want: rec.want, served: rec.served });
      const expectedBizCash = prevBizCash[i] + sRev[i] - sOp[i] - sCapex[i];
      businessError = Math.max(businessError, Math.abs(st.cash - expectedBizCash));
    }
    lastRecords = currentRecords;

    historyNet.push((localCashMonth + exportCashMonth - feesMonth - expenseMonth) / Math.max(1, totalPeopleNow));
    historyRation.push(fieldFoodMonth / Math.max(1, totalPeopleNow));
    let seekersEnd = 0;
    for (const t of active) seekersEnd += t.people;
    monthly.push({
      teams: active.length,
      entered: enteredMonth,
      exited: exitedMonth,
      seekers: clean(seekersEnd),
      residents: clean(residents),
      peakBeds: clean(peakBedsMonth),
      beds: innI !== undefined ? clean(biz[innI].capacity) : 0,
      exports: clean(exportsMonth),
      surplus: clean(surplusThisMonth),
      localCash: clean(localCashMonth),
      exportCash: clean(exportCashMonth)
    });
  }

  const snapshotMonths = [1, 3, 6, 12, 24, 36, 60, 120, 180, 240];
  const snapshots = snapshotMonths.map(sm => {
    const endMonth = Math.min(sm, months);
    const startMonth = Math.max(1, endMonth - 11);
    const arr = [];
    for (let i = 0; i < biz.length; i++) {
      const st = biz[i];
      let want = 0, served = 0, high = 0, highServed = 0, profit = 0;
      for (let m = startMonth; m <= endMonth; m++) {
        const rec = st.months[m - 1];
        if (!rec) continue;
        want += rec.want;
        served += rec.served;
        high += rec.high;
        highServed += rec.highServed;
        profit += rec.profit;
      }
      const last = st.months[endMonth - 1] || {
        count: st.sites, premium: st.premium, staff: st.staff, capacity: st.capacity,
        open: st.openCount, close: st.closeCount
      };
      arr.push({
        count: last.count,
        premium: last.premium,
        staff: last.staff,
        capacity: last.capacity,
        want: clean(want),
        served: clean(served),
        high: clean(high),
        highServed: clean(highServed),
        open: last.open,
        close: last.close,
        profit: clean(profit)
      });
    }
    return { month: sm, services: arr };
  });

  const activeCashEnd = split === 1 ? sharedCash : active.reduce((sum, t) => sum + t.cash, 0);
  const endCash = activeCashEnd + frozenCash;
  const metrics = {
    harvested: clean(harvestedTotal),
    raw: clean(rawTotal),
    inputs: clean(inputsTotal),
    exported: clean(exportedTotal),
    wasted: clean(wastedTotal),
    inventory: clean(invQty),
    localCash: clean(localCashTotal),
    exportCash: clean(exportCashTotal),
    merchantNet: clean(merchantNetTotal),
    fees: clean(feesTotal),
    expenses: clean(expensesTotal),
    startCash: clean(startCash),
    entrantCash: clean(entrantCashTotal),
    endCash: clean(endCash),
    stockError: clean(stockError),
    cashError: clean(cashError),
    businessError: clean(businessError),
    capHits: clean(capHits)
  };

  let story = '';
  if (storyWanted) {
    const events = storyEvents.filter(e => e && e.month <= months)
      .slice().sort((a, b) => a.month - b.month || a.idx - b.idx)
      .slice(0, 8);
    const lines = [`Устье, зерно ${seed}, ${o.tag || 'main'}: хроника решений хозяев.`];
    for (const e of events) {
      let outcome = '';
      if (e.type === 'close') {
        outcome = `закрыто в М${e.month}, осталось мощности ${e.capAfter}, штат ${e.staffAfter}`;
      } else if (e.doneMonth !== null && e.doneMonth !== undefined) {
        outcome = `готово в М${e.doneMonth}: мощность ${e.capAfter}, штат ${e.staffAfter}`;
        const st = biz[e.idx];
        let sum = 0;
        let n = 0;
        for (let m = e.doneMonth + 1; m <= Math.min(months, e.doneMonth + 3); m++) {
          const rec = st && st.months[m - 1];
          if (rec) {
            sum += rec.profit;
            n++;
          }
        }
        if (n > 0) outcome += `; средняя прибыль следующих ${n} мес. ${Math.round(sum / n)}`;
      } else {
        outcome = `срок до М${e.completeAt}, к концу опыта не завершено`;
      }
      lines.push(`М${e.month} ${e.service}: ${e.action} за ${Math.round(e.cost)} мед.; повод — ${e.reason}; ${outcome}.`);
    }
    story = lines.join(' ');
    if (story.length > 2000) story = story.slice(0, 1992) + '…';
  }

  return { metrics, monthly, snapshots, story };
}
