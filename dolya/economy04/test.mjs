// Проверки механики опыта 04. Чистые функции, без внешних обращений.
import { run } from './sim.mjs';

const DEF = {
  teams: 50,
  months: 120,
  k: 20,
  sub: 0.35,
  store: 3,
  shop: 1,
  mix: 1,
  exportRate: 0.6,
  lag: 2,
  discount: 0.7,
  reserve: 6,
  review: 3,
  budget: 80000,
  exit: 1,
  adaptive: 1,
  fee: 0.30,
  freeBed: 0,
  family: 1,
  remit: 1,
  leisure: 1,
  gear: 1,
  repair: 1,
  aid: 1,
  injury: 1,
  bribe: 0,
  loan: 0,
  scale: 1,
  split: 0,
  composition: 'mixed',
  seed: 1847,
  tag: 'grid'
};
const PEOPLE = {
  N: { dependants: 0, other: 0, bed: 2.5, house: 0, beer: 3, fun: 2, gear: 3, send: 10 },
  V: { dependants: 90, other: 40, bed: 0, house: 10, beer: 8, fun: 4, gear: 10, send: 15 },
  C: { dependants: 120, other: 60, bed: 0, house: 20, beer: 10, fun: 6, gear: 20, send: 20 }
};
const PARTIES = {
  young: { roles: 'NNNN', field: 20, days: 30, repair: 30, supply: 0, transport: 0, load: 1200 },
  regular: { roles: 'NNVVC', field: 20, days: 30, repair: 40, supply: 60, transport: 20, load: 2200 },
  deep: { roles: 'VVVVC', field: 30, days: 41, repair: 80, supply: 120, transport: 40, load: 3600 }
};

function approx(a, b, eps) {
  const tol = eps === undefined ? 1e-6 : eps;
  return Number.isFinite(a) && Number.isFinite(b) && Math.abs(a - b) <= tol;
}

function cfg(base) {
  const out = Object.assign({}, DEF);
  if (base && typeof base === 'object') {
    const keys = Object.keys(base);
    for (let i = 0; i < keys.length; i++) out[keys[i]] = base[keys[i]];
  }
  return out;
}

function makeRoster(src, o) {
  const teams = Math.max(0, Math.floor(Number.isFinite(o.teams) ? o.teams : 0));
  const baseRoster = Array.isArray(src) ? src.slice() : [];
  if (o.composition === 'young' || o.composition === 'regular' || o.composition === 'deep') {
    return Array.from({ length: teams }, () => o.composition);
  }
  if (o.composition === 'mixed') {
    const pat = ['young', 'regular', 'deep', 'regular', 'young'];
    return Array.from({ length: teams }, (_, i) => pat[i % 5]);
  }
  if (baseRoster.length === teams) return baseRoster;
  const fallback = baseRoster.length > 0 ? baseRoster : ['regular'];
  return Array.from({ length: teams }, (_, i) => fallback[i % fallback.length]);
}

function cloneAccount(acc, o, b) {
  const a = Object.assign({}, acc);
  a.personalCosts = Array.isArray(acc.personalCosts)
    ? acc.personalCosts.map((x) => Object.assign({}, x))
    : [];
  a.idle = Array.isArray(acc.idle)
    ? acc.idle.map((x) => Object.assign({}, x))
    : [];
  const bFam = Number.isFinite(b.family) && b.family !== 0 ? b.family : 1;
  const bRem = Number.isFinite(b.remit) && b.remit !== 0 ? b.remit : 1;
  const bLei = Number.isFinite(b.leisure) && b.leisure !== 0 ? b.leisure : 1;
  const bGea = Number.isFinite(b.gear) && b.gear !== 0 ? b.gear : 1;
  const fam = Number.isFinite(o.family) ? o.family : bFam;
  const rem = Number.isFinite(o.remit) ? o.remit : bRem;
  const lei = Number.isFinite(o.leisure) ? o.leisure : bLei;
  const gea = Number.isFinite(o.gear) ? o.gear : bGea;
  const fb = !!(o.freeBed !== undefined ? o.freeBed : b.freeBed);
  const fix = (x) => {
    x.family = (x.family || 0) * (fam / bFam);
    x.remit = (x.remit || 0) * (rem / bRem);
    x.leisure = (x.leisure || 0) * (lei / bLei);
    x.kit = (x.kit || 0) * (gea / bGea);
    if (fb) x.bed = 0;
    x.hard = (x.food || 0) + (x.bed || 0) + (x.housing || 0) + (x.family || 0);
    x.full = x.hard + (x.remit || 0) + (x.leisure || 0) + (x.kit || 0);
    return x;
  };
  a.personalCosts = a.personalCosts.map(fix);
  a.idle = a.idle.map(fix);
  if (Number.isFinite(o.fee)) a.fee = o.fee;
  return { account: a };
}

function buildObjectPlan(plan, base, o) {
  const src = plan && typeof plan === 'object' ? plan : {};
  const b = cfg(base);
  const accounts = {};
  const srcAcc = src.accounts && typeof src.accounts === 'object' ? src.accounts : {};
  const types = ['young', 'regular', 'deep'];
  for (let i = 0; i < types.length; i++) {
    const t = types[i];
    const acc = srcAcc[t];
    if (!acc) continue;
    const cloned = cloneAccount(acc, o, b);
    const a = cloned.account;
    const rep = PARTIES[t] ? PARTIES[t].repair : 0;
    const oldRep = Number.isFinite(b.repair) ? b.repair : 1;
    const newRep = Number.isFinite(o.repair) ? o.repair : oldRep;
    a.expedition = (a.expedition || 0) + rep * (newRep - oldRep);
    accounts[t] = a;
  }
  const world = {
    sites: Array.isArray(src.world && src.world.sites)
      ? src.world.sites.map((s) => Object.assign({}, s))
      : [],
    weights: Array.isArray(src.world && src.world.weights)
      ? src.world.weights.slice()
      : []
  };
  return {
    world,
    accounts,
    roster: makeRoster(src.roster, o)
  };
}

function cloneWorld(world, sites, weights) {
  return {
    sites: sites.map((s) => Object.assign({}, s)),
    weights: weights.slice()
  };
}

function expectedPersonal(role, field, days, b) {
  const p = PEOPLE[role];
  const m = days / 30;
  const h = days - field;
  const food = 2 * h;
  const bed = (b.freeBed ? 0 : p.bed) * h;
  const housing = p.house * m;
  const family = Math.max(0, p.dependants - p.other) * m * (b.family === undefined ? 1 : b.family);
  const remit = p.send * m * (b.remit === undefined ? 1 : b.remit);
  const leisure = (p.beer + p.fun) * m * (b.leisure === undefined ? 1 : b.leisure);
  const kit = p.gear * m * (b.gear === undefined ? 1 : b.gear);
  const hard = food + bed + housing + family;
  return { food, bed, housing, family, remit, leisure, kit, hard, full: hard + remit + leisure + kit };
}

export function test(plan, base) {
  const B = cfg(base);
  const P = typeof plan === 'function' ? plan(B) : plan;
  const names = [];
  const add = (name, ok) => {
    if (!ok) throw Error('проверка не пройдена: ' + name);
    if (names.indexOf(name) >= 0) throw Error('повтор имени проверки: ' + name);
    names.push(name);
  };
  const getPlan = (o) => {
    if (typeof plan === 'function') return plan(o);
    return buildObjectPlan(plan, base, o);
  };
  const baseO = (extra) => Object.assign({}, B, extra || {});
  const quiet = {
    injury: 0,
    aid: 0,
    bribe: 0,
    loan: 0,
    shop: 0,
    mix: 1,
    adaptive: 0,
    split: 0,
    scale: 1,
    store: 0,
    exportRate: 0,
    budget: 0,
    discount: 0.7,
    lag: 2,
    review: 3,
    reserve: 6,
    exit: 0
  };
  const q = (extra) => baseO(Object.assign({}, quiet, extra || {}));
  const planQ = (o) => getPlan(o);

  // 1. Ручные сметы трёх отрядов по формулам design и LOCAL.
  {
    const b = B;
    const checkType = (type) => {
      const party = PARTIES[type];
      const roles = party.roles.split('');
      const acc = P.accounts[type];
      const n = roles.length;
      const heads = n + (type === 'deep' ? 1 : 0);
      let ok = acc && acc.n === n && acc.heads === heads && acc.shares === n + 1;
      ok = ok && approx(acc.rate, 30 / party.days, 1e-12);
      ok = ok && approx(acc.deposit, 20 * heads, 1e-12);
      const food = 2 * heads * party.field;
      const wage = type === 'deep' ? 20 * party.field : 0;
      const exp = food + wage + party.repair * (b.repair === undefined ? 1 : b.repair) +
        party.supply + party.transport;
      ok = ok && approx(acc.food, food) && approx(acc.wage, wage) && approx(acc.expedition, exp);
      let sumHard = 0;
      let sumFull = 0;
      let okPc = acc && Array.isArray(acc.personalCosts) && acc.personalCosts.length === n;
      for (let j = 0; j < n; j++) {
        const expPc = expectedPersonal(roles[j], party.field, party.days, b);
        const pc = okPc ? acc.personalCosts[j] : {};
        for (const key of ['food', 'bed', 'housing', 'family', 'remit', 'leisure', 'kit', 'hard', 'full']) {
          if (!approx(pc[key], expPc[key], 1e-7)) okPc = false;
        }
        sumHard += expPc.hard;
        sumFull += expPc.full;
      }
      ok = ok && okPc && approx(acc.hard, sumHard, 1e-7) && approx(acc.full, sumFull, 1e-7);
      let okIdle = acc && Array.isArray(acc.idle) && acc.idle.length === n;
      for (let j = 0; j < n; j++) {
        const expIdle = expectedPersonal(roles[j], 0, 30, b);
        const id = okIdle ? acc.idle[j] : {};
        for (const key of ['food', 'bed', 'housing', 'family', 'remit', 'leisure', 'kit', 'hard', 'full']) {
          if (!approx(id[key], expIdle[key], 1e-7)) okIdle = false;
        }
      }
      ok = ok && okIdle;
      const gross = party.load;
      const shares = n + 1;
      const fee = b.fee === undefined ? 0.3 : b.fee;
      const pot = (gross * (1 - fee) - exp) / shares;
      ok = ok && approx(acc.gross, gross) && approx(acc.pot, pot, 1e-7);
      const hardMonth = (exp + sumHard) * (30 / party.days);
      ok = ok && approx(acc.monthLoad, gross * (30 / party.days), 1e-7);
      return ok && hardMonth > 0;
    };
    add('сметы_трёх_отрядов', checkType('young') && checkType('regular') && checkType('deep'));
  }

  // 2. Неполная доля: личная касса подвела раньше котла.
  {
    const o0 = q({ teams: 1, composition: 'regular', months: 1, reserve: 0, exit: 1, split: 0 });
    const p0 = planQ(o0);
    const r0 = run(o0, p0);
    const o1 = q({ teams: 1, composition: 'regular', months: 1, reserve: 0, exit: 1, split: 1 });
    const p1 = planQ(o1);
    const r1 = run(o1, p1);
    const ok = r0.metrics.broke >= 1 && r0.metrics.personalExit >= 1 &&
      r1.metrics.broke >= 1 && r1.metrics.personalExit === 0;
    add('неполная_доля_дольщика', ok);
  }

  // 3. Пустой выход: запас участка равен нулю, но расход выхода остаётся.
  {
    const emptyWorld = cloneWorld(P.world, P.world.sites.map((s) =>
      Object.assign({}, s, { cap: 0, growth: 0 })), P.world.weights);
    const pEmpty = { world: emptyWorld, accounts: P.accounts, roster: ['young'] };
    const o = q({ teams: 1, composition: 'young', months: 1 });
    const r = run(o, pEmpty);
    const acc = P.accounts.young;
    const ok = approx(r.metrics.harvested, 0) && approx(r.metrics.rawCash, 0) &&
      approx(r.metrics.travel, acc.expedition * acc.rate, 1e-7) &&
      r.metrics.activeMonths === 1 && r.metrics.teamMonths === 1;
    add('пустой_выход_несёт_расход', ok);
  }

  // 4. Залог замораживает доступность, но не списывается в расход.
  {
    const o = q({ teams: 1, composition: 'regular', months: 2 });
    const p = planQ(o);
    const r = run(o, p);
    const acc = p.accounts.regular;
    const idle = acc.idle || [];
    let idleHard = 0;
    for (let i = 0; i < idle.length; i++) idleHard += idle[i].hard;
    let activeHard = 0;
    for (let i = 0; i < acc.personalCosts.length; i++) activeHard += acc.personalCosts[i].hard * acc.rate;
    const startExpected = (B.reserve === undefined ? 6 : B.reserve) * idleHard + acc.deposit + acc.expedition;
    const ok = approx(r.metrics.travel, acc.expedition * acc.rate, 1e-7) &&
      approx(r.metrics.start, startExpected, 1e-7) &&
      approx(r.metrics.hard, activeHard + idleHard, 1e-7) &&
      r.metrics.activeMonths === 1 && r.metrics.teamMonths === 2;
    add('залог_заморозка_без_списания', ok);
  }

  // 5. Дни дома: активный паёк считается по personalCosts, простой — по idle.
  {
    const o = q({ teams: 1, composition: 'young', months: 1 });
    const p = planQ(o);
    const r = run(o, p);
    const acc = p.accounts.young;
    let activeHard = 0;
    for (let i = 0; i < acc.personalCosts.length; i++) activeHard += acc.personalCosts[i].hard * acc.rate;
    let idleHard = 0;
    for (let i = 0; i < acc.idle.length; i++) idleHard += acc.idle[i].hard;
    const ok = approx(r.metrics.hard, activeHard, 1e-7) && idleHard > activeHard &&
      r.metrics.activeMonths === 1;
    add('домашние_дни_смягчают_паёк', ok);
  }

  // 6. Наёмный охранник уже оплачен и не получает долю.
  {
    const o = q({ teams: 1, composition: 'deep', months: 1 });
    const p = planQ(o);
    const r = run(o, p);
    const acc = p.accounts.deep;
    let activeHard = 0;
    for (let i = 0; i < acc.personalCosts.length; i++) activeHard += acc.personalCosts[i].hard * acc.rate;
    const ok = acc.heads === 6 && acc.shares === 6 && acc.n === 5 &&
      approx(acc.wage, 600, 1e-9) && approx(acc.food, 360, 1e-9) &&
      approx(acc.deposit, 120, 1e-9) &&
      approx(r.metrics.travel, acc.expedition * acc.rate, 1e-7) &&
      approx(r.metrics.hard, activeHard, 1e-7) &&
      r.metrics.activeMonths === 1;
    add('наём_охранника_в_смете', ok);
  }

  // 7. Долговой график: 200 под 1% и по 20 тела десять месяцев, итого 211.
  {
    const o = q({ teams: 1, composition: 'regular', months: 12, loan: 1, exit: 0, reserve: 6 });
    const p = planQ(o);
    const r = run(o, p);
    const ok = approx(r.metrics.borrowed, 200, 1e-9) &&
      approx(r.metrics.principal, 200, 1e-7) &&
      approx(r.metrics.interest, 11, 1e-7) &&
      r.monthly.length === 12;
    add('долговой_график_10_месяцев', ok);
  }

  // 8. Отсутствие двойных трат: свободная касса сходится с потоками и накоплением.
  {
    const o = baseO({
      teams: 10, composition: 'mixed', months: 12, budget: 160000,
      exportRate: 0.6, store: 3, split: 0, exit: 0, injury: 0,
      aid: 0, bribe: 0, loan: 0, shop: 1, mix: 1, adaptive: 1,
      reserve: 6, scale: 1, review: 3, lag: 2, discount: 0.7
    });
    const p = getPlan(o);
    const r = run(o, p);
    const m = r.metrics;
    const expectedEnd = m.start + m.borrowed +
      (m.rawCash + m.inputCash + m.exportCash) -
      (m.fees + m.travel + m.hard + m.leisure + m.remit + m.gear +
        m.rent + m.care + m.aidCash + m.bribes + m.interest + m.principal);
    const ok = approx(expectedEnd, m.end, 1e-5) && m.cashError < 1e-5 &&
      m.gear > 0 && m.stockError < 1e-5;
    add('баланс_без_двойных_трат', ok);
  }

  // 9. Необязательные привычки урезаются, а обязательная нужда остаётся.
  {
    const o = q({ teams: 1, composition: 'young', months: 1, reserve: 0, exit: 1 });
    const p = planQ(o);
    const r = run(o, p);
    const acc = p.accounts.young;
    let plannedOpt = 0;
    for (let i = 0; i < acc.personalCosts.length; i++) {
      plannedOpt += (acc.personalCosts[i].leisure + acc.personalCosts[i].kit +
        acc.personalCosts[i].remit) * acc.rate;
    }
    const m = r.metrics;
    const ok = approx(m.cut, plannedOpt, 1e-7) &&
      approx(m.leisure, 0, 1e-9) && approx(m.gear, 0, 1e-9) &&
      approx(m.remit, 0, 1e-9) && m.hard > 0 && m.personalExit >= 1;
    add('необязательные_привычки_по_остатку', ok);
  }

  // 10. Семейства не заменяют друг друга в заказах города.
  {
    const oneSite = [{ id: 0, f: 0, zone: 0, good: 0, growth: 0, cap: 100, price: 2000 }];
    const pOther = {
      world: cloneWorld(P.world, oneSite, [0, 1]),
      accounts: P.accounts,
      roster: ['young']
    };
    const pSame = {
      world: cloneWorld(P.world, oneSite, [1, 0]),
      accounts: P.accounts,
      roster: ['young']
    };
    const o = baseO({
      teams: 1, composition: 'young', months: 1, budget: 100000,
      exportRate: 0, store: 0, exit: 0, adaptive: 1, split: 0,
      injury: 0, aid: 0, bribe: 0, loan: 0, shop: 0, mix: 1,
      reserve: 6, scale: 1
    });
    const rOther = run(o, pOther);
    const rSame = run(o, pSame);
    const ok = rOther.metrics.harvested > 0 &&
      approx(rOther.metrics.rawCash, 0, 1e-9) &&
      rSame.metrics.rawCash > 0 && rSame.metrics.raw > 0;
    add('семейства_не_заменяют_друг_друга', ok);
  }

  // 11. Рецепты мастерских: полная пара семейств, оплата только сырья, маржа мастера.
  {
    const sites4 = [0, 1, 2, 3].map((f) => ({
      id: f, f, zone: 0, good: f, growth: 0, cap: 100, price: 2000
    }));
    const p4 = {
      world: cloneWorld(P.world, sites4, [0.25, 0.25, 0.25, 0.25]),
      accounts: P.accounts,
      roster: Array.from({ length: 20 }, () => 'young')
    };
    const o1 = baseO({
      teams: 20, composition: 'young', months: 1, budget: 40000,
      exportRate: 0, store: 0, exit: 0, adaptive: 0, split: 0,
      injury: 0, aid: 0, bribe: 0, loan: 0, shop: 1, mix: 1,
      reserve: 6, scale: 10
    });
    const r1 = run(o1, p4);
    const o0 = Object.assign({}, o1, { shop: 0 });
    const r0 = run(o0, p4);
    const m1 = r1.metrics;
    const m0 = r0.metrics;
    const ok = m1.finalCash > 0 &&
      approx(m1.finalCash, 1.5 * m1.inputCash, 1e-6) &&
      approx(m1.inputs * 2000, m1.inputCash, 1e-6) &&
      m1.inputs > 0 &&
      m1.rawCash <= 28000 + 1e-6 &&
      m1.finalCash <= 12000 + 1e-6 &&
      approx(m0.finalCash, 0, 1e-9) && approx(m0.inputCash, 0, 1e-9) &&
      m0.rawCash > 0 && m0.rawCash <= 40000 + 1e-6;
    add('рецепты_полный_комплект_и_маржа', ok);
  }

  // 12. Склад: срок, вместимость, аренда и списание без дохода из запаса.
  {
    const baseStore = {
      teams: 10, composition: 'young', months: 4, budget: 0,
      exportRate: 0, exit: 0, adaptive: 0, split: 0, injury: 0,
      aid: 0, bribe: 0, loan: 0, shop: 0, mix: 1, reserve: 6, scale: 1
    };
    const o6 = baseO(Object.assign({}, baseStore, { store: 6 }));
    const o0 = baseO(Object.assign({}, baseStore, { store: 0 }));
    const r6 = run(o6, getPlan(o6));
    const r0 = run(o0, getPlan(o0));
    const m6 = r6.metrics;
    const m0 = r0.metrics;
    const ok = m6.inventory > 0 && m6.inventory <= 20 + 1e-6 &&
      m6.rent > 0 && m6.wasted < m6.harvested &&
      approx(m0.inventory, 0, 1e-9) && approx(m0.rent, 0, 1e-9) &&
      approx(m0.wasted, m0.harvested, 1e-6) &&
      r6.monthly[3].inventory <= 20 + 1e-6;
    add('склад_аренда_и_списание_срока', ok);
  }

  // 13. Выкуп идёт ровно через lag месяцев и не раньше.
  {
    const baseLag = {
      teams: 10, composition: 'young', months: 4, budget: 0,
      exportRate: 0.6, discount: 0.7, exit: 0, adaptive: 0,
      split: 0, injury: 0, aid: 0, bribe: 0, loan: 0, shop: 0,
      mix: 1, reserve: 6, scale: 1, store: 6, lag: 2
    };
    const o2 = baseO(baseLag);
    const o6 = baseO(Object.assign({}, baseLag, { lag: 6 }));
    const r2 = run(o2, getPlan(o2));
    const r6 = run(o6, getPlan(o6));
    const ok = approx(r2.monthly[0].exported, 0, 1e-9) &&
      approx(r2.monthly[1].exported, 0, 1e-9) &&
      r2.monthly[2].exported > 0 &&
      r2.metrics.exported > 0 && r2.metrics.exportCash > 0 &&
      approx(r6.metrics.exported, 0, 1e-9) &&
      r6.metrics.surplus > 0;
    add('выкуп_через_лаг_и_без_раннего', ok);
  }

  // 14. Конкуренция: общий запас участка делится пропорционально заявкам.
  {
    const one = [{ id: 0, f: 0, zone: 0, good: 0, growth: 0, cap: 1, price: 2000 }];
    const pOne = {
      world: cloneWorld(P.world, one, [1]),
      accounts: P.accounts,
      roster: Array.from({ length: 30 }, () => 'young')
    };
    const pSingle = {
      world: cloneWorld(P.world, one, [1]),
      accounts: P.accounts,
      roster: ['young']
    };
    const o = baseO({
      teams: 30, composition: 'young', months: 1, budget: 0,
      exportRate: 0, store: 0, exit: 0, adaptive: 0, split: 0,
      injury: 0, aid: 0, bribe: 0, loan: 0, shop: 0, mix: 1,
      reserve: 6, scale: 1
    });
    const rMany = run(o, pOne);
    const oOne = Object.assign({}, o, { teams: 1 });
    const rOne = run(oOne, pSingle);
    const ok = approx(rMany.metrics.harvested, 1, 1e-6) &&
      rMany.metrics.harvested > rOne.metrics.harvested &&
      rMany.metrics.activeMonths === 30 && rMany.metrics.stockError < 1e-6;
    add('конкуренция_делит_запас_поровну', ok);
  }

  // 15. Исчерпание средств: exit=1 уводит, exit=0 копит бесконечный долг.
  {
    const baseEx = {
      teams: 1, composition: 'young', months: 12, budget: 0,
      exportRate: 0, store: 0, adaptive: 0, split: 0, injury: 0,
      aid: 0, bribe: 0, loan: 0, shop: 0, mix: 1, reserve: 6, scale: 1,
      review: 24
    };
    const o1 = baseO(Object.assign({}, baseEx, { exit: 1 }));
    const o0 = baseO(Object.assign({}, baseEx, { exit: 0 }));
    const r1 = run(o1, getPlan(o1));
    const r0 = run(o0, getPlan(o0));
    const ok = r1.metrics.alive === 0 && r1.metrics.broke === 1 &&
      r1.metrics.teamMonths === 7 && r1.metrics.activeMonths === 1 &&
      r0.metrics.alive === 1 && r0.metrics.broke === 0 && r0.metrics.changed === 0 &&
      r0.metrics.teamMonths === 12 && r0.metrics.activeMonths === 1 &&
      r0.metrics.end < 0;
    add('исчерпание_средств_и_бесконечный_долг', ok);
  }

  // 16. Балансы участков, товара и касс, все поля конечны.
  {
    const o = baseO({
      teams: 20, composition: 'mixed', months: 24, budget: 80000,
      exportRate: 0.6, store: 3, split: 0, exit: 1, adaptive: 1,
      shop: 1, mix: 1, reserve: 6, review: 3, lag: 2, discount: 0.7,
      injury: 1, aid: 1, bribe: 0, loan: 0, scale: 1
    });
    const p = getPlan(o);
    const r = run(o, p);
    const m = r.metrics;
    let finite = true;
    const keys = Object.keys(m);
    for (let i = 0; i < keys.length; i++) {
      if (!Number.isFinite(m[keys[i]])) finite = false;
    }
    let sumRaw = 0;
    let sumInput = 0;
    let sumFinal = 0;
    let sumExportCash = 0;
    let sumExported = 0;
    let sumSurplus = 0;
    let sumTravel = 0;
    let sumHard = 0;
    let sumFees = 0;
    let sumBroke = 0;
    let sumChanged = 0;
    for (let i = 0; i < r.monthly.length; i++) {
      const row = r.monthly[i];
      sumRaw += row.rawCash;
      sumInput += row.inputCash;
      sumFinal += row.finalCash;
      sumExportCash += row.exportCash;
      sumExported += row.exported;
      sumSurplus += row.surplus;
      sumTravel += row.travel;
      sumHard += row.hard;
      sumFees += row.fees;
      sumBroke += row.broke;
      sumChanged += row.changed;
    }
    const ok = finite && r.monthly.length === 24 &&
      m.stockError < 1e-5 && m.cashError < 1e-5 &&
      r.monthly[23].alive === m.alive &&
      approx(sumRaw, m.rawCash, 1e-5) &&
      approx(sumInput, m.inputCash, 1e-5) &&
      approx(sumFinal, m.finalCash, 1e-5) &&
      approx(sumExportCash, m.exportCash, 1e-5) &&
      approx(sumExported, m.exported, 1e-5) &&
      approx(sumSurplus, m.surplus, 1e-5) &&
      approx(sumTravel, m.travel, 1e-5) &&
      approx(sumHard, m.hard, 1e-5) &&
      approx(sumFees, m.fees, 1e-5) &&
      approx(sumBroke, m.broke, 1e-6) &&
      approx(sumChanged, m.changed, 1e-6) &&
      approx(m.harvested - m.raw - m.inputs - m.exported - m.wasted,
        m.inventory, 1e-5);
    add('балансы_и_конечные_числа', ok);
  }

  // 17. Повтор вызова даёт тот же результат.
  {
    const o = baseO({
      teams: 8, composition: 'mixed', months: 12, budget: 80000,
      exportRate: 0.6, store: 3, exit: 0, split: 0, adaptive: 1,
      shop: 1, mix: 1, reserve: 6, review: 3, lag: 2, discount: 0.7,
      injury: 1, aid: 1, bribe: 0, loan: 0, scale: 1
    });
    const p = getPlan(o);
    const r1 = run(o, p);
    const r2 = run(o, p);
    const keys = Object.keys(r1.metrics);
    let same = keys.length === Object.keys(r2.metrics).length;
    for (let i = 0; i < keys.length; i++) {
      if (r1.metrics[keys[i]] !== r2.metrics[keys[i]]) same = false;
    }
    if (r1.monthly.length !== r2.monthly.length) same = false;
    for (let i = 0; i < r1.monthly.length && same; i++) {
      const a = r1.monthly[i];
      const b = r2.monthly[i];
      const ks = Object.keys(a);
      for (let j = 0; j < ks.length; j++) {
        if (a[ks[j]] !== b[ks[j]]) same = false;
      }
    }
    add('детерминированный_повтор_вызова', same);
  }

  // 18. Традиция aid=2 берёт 10% положительного остатка, не складываясь с 200/100.
  {
    const one = [{ id: 0, f: 0, zone: 0, good: 0, growth: 0, cap: 100, price: 2000 }];
    const pOne = {
      world: cloneWorld(P.world, one, [1]),
      accounts: P.accounts,
      roster: ['young']
    };
    const baseAid = {
      teams: 1, composition: 'young', months: 1, budget: 100000,
      exportRate: 0, store: 0, exit: 0, adaptive: 0, split: 0,
      injury: 0, bribe: 0, loan: 0, shop: 0, mix: 1, reserve: 6, scale: 10
    };
    const o0 = baseO(Object.assign({}, baseAid, { aid: 0 }));
    const o1 = baseO(Object.assign({}, baseAid, { aid: 1 }));
    const o2 = baseO(Object.assign({}, baseAid, { aid: 2 }));
    const r0 = run(o0, pOne);
    const r1 = run(o1, pOne);
    const r2 = run(o2, pOne);
    const m2 = r2.metrics;
    const residual = m2.rawCash + m2.inputCash + m2.exportCash -
      m2.fees - m2.travel - m2.rent - m2.care - m2.bribes - m2.interest - m2.principal;
    const ok = approx(r0.metrics.aidCash, 0, 1e-9) &&
      approx(r1.metrics.aidCash, 0, 1e-9) &&
      m2.aidCash > 0 && approx(m2.aidCash, 0.1 * residual, 1e-5);
    add('традиции_не_суммируются_10_процентов', ok);
  }

  // 19. Травмы отключены при injury=0 и дают помощь при injury=2.
  {
    const baseInj = {
      teams: 20, composition: 'mixed', months: 120, budget: 160000,
      exportRate: 0.6, store: 3, exit: 0, adaptive: 1, split: 0,
      aid: 1, bribe: 0, loan: 0, shop: 1, mix: 1, reserve: 6,
      review: 3, lag: 2, discount: 0.7, scale: 1
    };
    const o0 = baseO(Object.assign({}, baseInj, { injury: 0 }));
    const o2 = baseO(Object.assign({}, baseInj, { injury: 2 }));
    const r0 = run(o0, getPlan(o0));
    const r2 = run(o2, getPlan(o2));
    const ok = approx(r0.metrics.care, 0, 1e-9) && approx(r0.metrics.aidCash, 0, 1e-9) &&
      r2.metrics.care > 0 && r2.metrics.aidCash > 0 &&
      r2.metrics.care >= r0.metrics.care;
    add('лекарь_и_утраты_при_травмах', ok);
  }

  // 20. Взятка только при bribe=1.
  {
    const baseBribe = {
      teams: 20, composition: 'mixed', months: 60, budget: 160000,
      exportRate: 0.6, store: 3, exit: 0, adaptive: 1, split: 0,
      injury: 0, aid: 0, loan: 0, shop: 1, mix: 1, reserve: 6,
      review: 3, lag: 2, discount: 0.7, scale: 1
    };
    const o0 = baseO(Object.assign({}, baseBribe, { bribe: 0 }));
    const o1 = baseO(Object.assign({}, baseBribe, { bribe: 1 }));
    const r0 = run(o0, getPlan(o0));
    const r1 = run(o1, getPlan(o1));
    const ok = approx(r0.metrics.bribes, 0, 1e-9) &&
      r1.metrics.bribes > 0 && r1.metrics.bribes % 10 === 0 &&
      r1.metrics.cashError < 1e-5;
    add('взятки_только_при_флаге', ok);
  }

  // 21. Равные доли и общая касса: разная уязвимость дольщика.
  {
    const baseSplit = {
      teams: 2, composition: 'young', months: 1, budget: 0,
      exportRate: 0, store: 0, adaptive: 0, injury: 0, aid: 0,
      bribe: 0, loan: 0, shop: 0, mix: 1, reserve: 0, scale: 1,
      exit: 1
    };
    const o0 = baseO(Object.assign({}, baseSplit, { split: 0 }));
    const o1 = baseO(Object.assign({}, baseSplit, { split: 1 }));
    const r0 = run(o0, getPlan(o0));
    const r1 = run(o1, getPlan(o1));
    const ok = r0.metrics.personalExit === 2 && r1.metrics.personalExit === 0 &&
      r0.metrics.broke === 2 && r1.metrics.broke === 2;
    add('равные_доли_против_общей_кассы', ok);
  }

  // 22. История для контрольного случая и пустая строка для остальных.
  {
    const o0 = baseO({
      seed: 1847, tag: 'grid', teams: 50, composition: 'mixed',
      months: 6, budget: 80000, exportRate: 0.6, split: 0
    });
    const o1 = Object.assign({}, o0, { split: 1 });
    const p0 = getPlan(o0);
    const p1 = getPlan(o1);
    const r0 = run(o0, p0);
    const r1 = run(o1, p1);
    let targetNum = 1;
    for (let i = 0; i < p0.roster.length; i++) {
      if (p0.roster[i] === 'regular') {
        targetNum = i + 1;
        break;
      }
    }
    const tag = 'regular №' + targetNum;
    const oOther = Object.assign({}, o0, { seed: 7051 });
    const rOther = run(oOther, getPlan(oOther));
    const ok = typeof r0.story === 'string' && r0.story.length > 0 &&
      r0.story.length <= 1600 && r1.story.length > 0 && r1.story.length <= 1600 &&
      r0.story.indexOf(tag) >= 0 && r1.story.indexOf(tag) >= 0 &&
      rOther.story === '';
    add('история_и_тот_же_regular', ok);
  }

  // 23. Масштаб меняет заявку линейно при том же зерне.
  {
    const one = [{ id: 0, f: 0, zone: 0, good: 0, growth: 100, cap: 100, price: 2000 }];
    const pOne = {
      world: cloneWorld(P.world, one, [1]),
      accounts: P.accounts,
      roster: Array.from({ length: 5 }, () => 'young')
    };
    const baseScale = {
      teams: 5, composition: 'young', months: 1, budget: 0,
      exportRate: 0, store: 0, exit: 0, adaptive: 0, split: 0,
      injury: 0, aid: 0, bribe: 0, loan: 0, shop: 0, mix: 1,
      reserve: 6
    };
    const oHalf = baseO(Object.assign({}, baseScale, { scale: 0.5 }));
    const oOneHalf = baseO(Object.assign({}, baseScale, { scale: 1.5 }));
    const rHalf = run(oHalf, pOne);
    const rOneHalf = run(oOneHalf, pOne);
    const ok = rHalf.metrics.harvested > 0 &&
      approx(rOneHalf.metrics.harvested, 3 * rHalf.metrics.harvested, 1e-5);
    add('масштаб_заявки_и_зёрна', ok);
  }

  if (names.length < 18) throw Error('мало проверок');
  return names;
}
