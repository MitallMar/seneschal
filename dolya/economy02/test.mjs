import { run, matchExact, matchFamily, growStock, tripCost } from './sim.mjs';

const needKeys = [
  'trips', 'short', 'unsold', 'failed', 'deep', 'switches', 'familySwitches',
  'scouts', 'requested', 'extracted', 'lost', 'sold', 'discarded', 'orders',
  'localOrders', 'localSold', 'profit', 'costs', 'revenue', 'stockError',
  'cashError', 'minStock', 'active', 'viable', 'topShare', 'captainProfit',
  'captainTrips', 'captainDeep', 'captainScouts', 'captainSwitches',
  'captainLate', 'lateProfit',
];

const close = (a, b, eps) => Math.abs(a - b) <= (eps === undefined ? 1e-6 : eps);
const check = (cond, msg) => { if (!cond) throw Error(msg); };

const mkSite = (id, f, good, zone, growth, cap, price) => ({ id, f, good, zone, growth, cap, price });
const mkWorld = (sites, orders, extra) => {
  const w = { sites, orders };
  if (extra) {
    for (const key of Object.keys(extra)) w[key] = extra[key];
  }
  return w;
};
const mkLot = (good, f, price, qty) => ({
  agent: 0, site: 0, f, good, price, qty, offered: qty, cost: 0,
  soldCity: 0, revCity: 0, soldLocal: 0, revLocal: 0, revenue: 0,
});
const opt = (base, extra) => {
  const o = { ...base };
  for (const key of Object.keys(extra)) o[key] = extra[key];
  return o;
};

export const test = (layout, base) => {
  const passed = [];
  const add = (name, body) => {
    try {
      body();
      passed.push(name);
    } catch (err) {
      const msg = err && err.message ? err.message : String(err);
      throw Error(name + ': ' + msg);
    }
  };

  add('fill_cap_boundary', () => {
    const g1 = growStock(9, 10, 5);
    check(g1.stock === 10 && close(g1.added, 1, 1e-12), 'нет остановки на границе');
    const g2 = growStock(10, 10, 5);
    check(g2.stock === 10 && g2.added === 0, 'запас растёт выше границы');
    const g3 = growStock(2, 10, 3);
    check(close(g3.stock, 5, 1e-12) && close(g3.added, 3, 1e-12), 'обычный прирост');
    const g4 = growStock(4, 10, 0);
    check(close(g4.stock, 4, 1e-12) && close(g4.added, 0, 1e-12), 'нулевой прирост');
  });

  add('exhaustion', () => {
    const world = mkWorld([mkSite(0, 0, 0, 0, 0, 0.4, 100)], [0.4, 0, 0, 0, 0]);
    const o = opt(base, {
      k: 5, seed: 123, teams: 1, years: 2 / 24, policy: 'repeat',
      local: 0, skill: 0, sub: 0,
    });
    const r = run(o, world);
    check(r.trips === 1, 'ожидался один рейс');
    check(r.short === 1, 'рейс не помечен коротким');
    check(close(r.extracted, 0.4, 1e-9), 'взято не по остатку');
    check(r.minStock < 1e-9, 'участок не истощён');
    check(r.stockError < 1e-6, 'ошибка баланса запаса');
  });

  add('last_load_split', () => {
    const world = mkWorld([mkSite(0, 0, 0, 0, 0, 1, 100)], [1, 0, 0, 0, 0]);
    const o = opt(base, {
      k: 5, seed: 777, teams: 2, years: 2 / 24, policy: 'free',
      local: 0, skill: 0, sub: 0,
    });
    const r = run(o, world);
    check(r.trips === 2 && r.short === 2, 'двое не поделили последнюю ношу');
    check(close(r.extracted, 1, 1e-9), 'суммарно взято не весь остаток');
    check(r.minStock < 1e-9, 'остаток не обнулён');
    check(r.stockError < 1e-6, 'ошибка баланса запаса');
  });

  add('closed_order', () => {
    const lot = mkLot(0, 0, 100, 2);
    const sold = matchExact([lot], [1, 0, 0, 0, 0], false);
    check(close(sold, 1, 1e-9), 'продано не равно заказу');
    check(close(lot.qty, 1, 1e-9), 'остаток неверен');
    check(close(lot.revCity, 100, 1e-9), 'выручка неверна');
    const lot2 = mkLot(0, 0, 100, 0.3);
    const sold2 = matchExact([lot2], [1, 0, 0, 0, 0], false);
    check(close(sold2, 0.3, 1e-9) && close(lot2.qty, 0, 1e-9), 'заказ превышает остаток');
  });

  add('substitute_same_family', () => {
    const lot = mkLot(1, 0, 100, 1);
    const lots = [lot];
    const exact = matchExact(lots, [0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0], false);
    check(exact === 0 && close(lot.qty, 1, 1e-9), 'сорт подменил точный заказ');
    const pool = matchFamily(lots, [0.5, 0, 0, 0, 0], false);
    check(close(pool, 0.5, 1e-9), 'общий пул семьи не заполнен');
    check(close(lot.qty, 0.5, 1e-9) && close(lot.revCity, 50, 1e-9), 'следствия пула неверны');
  });

  add('no_cross_family', () => {
    const lot = mkLot(2, 1, 120, 1);
    const sold = matchFamily([lot], [1, 0, 0, 0, 0], false);
    check(sold === 0 && close(lot.qty, 1, 1e-9), 'чужое семейство закрыло заказ');
    const soldExact = matchExact([lot], [0, 0, 1, 0, 0], false);
    check(close(soldExact, 1, 1e-9), 'точный сорт не сработал');
  });

  add('local_demand', () => {
    const sites = [mkSite(0, 0, 0, 0, 1, 5, 100)];
    const world = mkWorld(sites, [1, 0, 0, 0, 0]);
    const common = {
      k: 5, seed: 4242, teams: 2, years: 4 / 24, policy: 'free',
      skill: 0, sub: 0,
    };
    const r1 = run(opt(base, { ...common, local: 1 }), world);
    const r0 = run(opt(base, { ...common, local: 0 }), world);
    check(r0.localOrders === 0 && r0.localSold === 0, 'местный спрос при local=0');
    check(r1.localOrders > 0, 'местный спрос не появился');
    check(r1.localSold > 0, 'местный спрос не куплен');
    check(r1.localSold <= r1.localOrders + 1e-6, 'местные продажи больше заказов');
    check(r1.trips === r0.trips, 'местный спрос изменил число рейсов');
    check(r1.revenue > r0.revenue + 1e-9, 'выручка без местных продаж');
    check(r1.costs > r0.costs + 1e-9, 'затраты потребителей не учтены');
    check(close(r1.revenue - r0.revenue, r1.costs - r0.costs, 1e-6), 'двойной учёт местных продаж');
    check(close(r1.profit, r0.profit, 1e-6), 'местный спрос создал лишний доход');
  });

  add('zero_activity', () => {
    const world = mkWorld([mkSite(0, 0, 0, 0, 0, 0, 100)], [0, 0, 0, 0, 0]);
    const o = opt(base, {
      k: 5, seed: 31, teams: 3, years: 4 / 24, policy: 'free',
      local: 1, skill: 1, sub: 0.35,
    });
    const r = run(o, world);
    for (const key of needKeys) {
      check(typeof r[key] === 'number' && Number.isFinite(r[key]), 'нечисловое поле ' + key);
    }
    check(r.trips === 0 && r.scouts === 0, 'были действия без запаса');
    check(r.localOrders === 0 && r.localSold === 0, 'местный спрос без активности');
    check(r.active === 0 && r.viable === 0 && r.topShare === 0, 'доли при нуле');
    check(r.profit === 0 && r.revenue === 0 && r.costs === 0, 'нулевой итог');
  });

  add('skill_bonus', () => {
    check(close(tripCost(0, 0, 1), tripCost(0, 0, 0), 1e-12), 'бонус до практики');
    check(tripCost(0, 10, 1) < tripCost(0, 0, 1), 'практика не снижает затраты');
    check(close(tripCost(0, 10, 0), tripCost(0, 0, 0), 1e-12), 'бонус при skill=0');
    const world = mkWorld([mkSite(0, 0, 0, 0, 1, 2, 100)], [1, 0, 0, 0, 0]);
    const common = {
      k: 5, seed: 55, teams: 1, years: 6 / 24, policy: 'repeat',
      local: 0, sub: 0,
    };
    const r1 = run(opt(base, { ...common, skill: 1 }), world);
    const r0 = run(opt(base, { ...common, skill: 0 }), world);
    check(r1.trips >= 4 && r1.trips === r0.trips, 'разное число рейсов');
    check(r1.costs < r0.costs - 1e-6, 'навык не снизил затраты');
    check(r1.profit > r0.profit + 1e-6, 'навык не улучшил итог');
  });

  add('captain_repeat', () => {
    const w = layout(opt(base, { k: 10, seed: 1847 }));
    const o = opt(base, {
      k: 10, seed: 1847, teams: 10, years: 1, policy: 'repeat',
      local: 0, skill: 0, sub: 0,
    });
    const r = run(o, w);
    check(r.captainTrips > 0, 'капитан не работал на старте');
    check(r.captainSwitches === 0 && r.captainDeep === 0, 'repeat сменил участок');
    check(r.captainScouts === 0, 'repeat занимался разведкой');
  });

  add('captain_upper', () => {
    const sites = [
      mkSite(0, 0, 0, 0, 1, 2, 100),
      mkSite(1, 1, 1, 2, 1, 5, 500),
    ];
    const world = mkWorld(sites, [1, 1, 0, 0, 0]);
    const common = {
      k: 5, seed: 61, teams: 1, years: 4 / 24,
      local: 0, skill: 0, sub: 0,
    };
    const up = run(opt(base, { ...common, policy: 'upper' }), world);
    const fr = run(opt(base, { ...common, policy: 'free' }), world);
    check(up.captainDeep === 0, 'upper ушёл на 6/8');
    check(up.captainTrips >= 2, 'upper не работал на четвёртом');
    check(fr.captainDeep >= 1, 'свободный капитан не пошёл глубже');
  });

  add('captain_family', () => {
    const sites = [
      mkSite(0, 0, 0, 0, 0, 0, 90),
      mkSite(1, 1, 1, 0, 1, 3, 120),
    ];
    const world = mkWorld(sites, [0, 1, 0, 0, 0]);
    const common = {
      k: 5, seed: 62, teams: 1, years: 2 / 24,
      local: 0, skill: 0, sub: 0,
    };
    const fa = run(opt(base, { ...common, policy: 'family' }), world);
    const fr = run(opt(base, { ...common, policy: 'free' }), world);
    check(fa.captainTrips === 0, 'семейное ограничение нарушено');
    check(fr.captainTrips >= 1, 'свободный капитан не сменил семейство');
  });

  add('captain_noscout', () => {
    const sites = [];
    sites.push(mkSite(0, 0, 0, 0, 0, 0, 100));
    for (let i = 1; i < 20; i++) sites.push(mkSite(i, 0, 0, 0, 1, 3, 100));
    const world = mkWorld(sites, [1, 0, 0, 0, 0]);
    const common = {
      k: 5, seed: 63, teams: 1, years: 3 / 24,
      local: 0, skill: 0, sub: 0,
    };
    const ns = run(opt(base, { ...common, policy: 'noScout' }), world);
    const fr = run(opt(base, { ...common, policy: 'free' }), world);
    check(ns.captainScouts === 0 && ns.captainTrips === 0, 'noScout открыл адрес');
    check(fr.captainScouts >= 1 && fr.captainTrips >= 1, 'свободный не разведал адрес');
  });

  add('no_foresight', () => {
    const site = mkSite(0, 0, 0, 0, 1, 3, 100);
    const baseOrders = [1, 0, 0, 0, 0];
    const seriesA = [];
    const seriesB = [];
    for (let t = 0; t < 4; t++) {
      const a = baseOrders.slice();
      const b = baseOrders.slice();
      if (t === 3) b[0] = 10;
      seriesA.push(a);
      seriesB.push(b);
    }
    const wA = mkWorld([site], baseOrders, { orderSeries: seriesA });
    const wB = mkWorld([site], baseOrders, { orderSeries: seriesB });
    const o = opt(base, {
      k: 5, seed: 71, teams: 1, years: 4 / 24, policy: 'repeat',
      local: 0, skill: 0, sub: 0,
    });
    const a = run(o, wA);
    const b = run(o, wB);
    for (const key of ['trips', 'requested', 'short', 'extracted', 'lost', 'scouts', 'switches', 'familySwitches', 'deep', 'topShare', 'minStock']) {
      check(close(a[key], b[key], 1e-9), 'будущее повлияло на ' + key);
    }
    check(a.captainTrips === b.captainTrips, 'будущее повлияло на рейсы капитана');
  });

  add('order_invariance', () => {
    const a1 = mkLot(0, 0, 100, 1);
    const b1 = mkLot(0, 0, 100, 2);
    const s1 = matchExact([a1, b1], [1.5, 0, 0, 0, 0], false);
    const a2 = mkLot(0, 0, 100, 1);
    const b2 = mkLot(0, 0, 100, 2);
    const s2 = matchExact([b2, a2], [1.5, 0, 0, 0, 0], false);
    check(close(s1, s2, 1e-9) && close(s1, 1.5, 1e-9), 'итог зависит от порядка');
    check(close(a1.soldCity, 0.5, 1e-9) && close(b1.soldCity, 1, 1e-9), 'пропорция неверна');
    check(close(a1.soldCity / a1.offered, b1.soldCity / b1.offered, 1e-9), 'доли не равны');
    check(close(a2.soldCity, 0.5, 1e-9) && close(b2.soldCity, 1, 1e-9), 'обратный порядок изменил доли');
  });

  add('repeatability', () => {
    const w = layout(opt(base, { k: 10, seed: 7051 }));
    const o = opt(base, {
      k: 10, seed: 7051, teams: 12, years: 1, policy: 'free',
      local: 1, skill: 1, sub: 0.35,
    });
    const wBefore = JSON.stringify(w);
    const oBefore = JSON.stringify(o);
    const r1 = run(o, w);
    const r2 = run(o, w);
    check(JSON.stringify(r1) === JSON.stringify(r2), 'повтор не совпал');
    check(JSON.stringify(w) === wBefore && JSON.stringify(o) === oBefore, 'вход изменён');
    for (const key of needKeys) {
      check(typeof r1[key] === 'number' && Number.isFinite(r1[key]), 'нечисловое поле ' + key);
    }
  });

  add('sub1_k_independent', () => {
    const ks = [5, 10, 20, 40, 80];
    let ref = null;
    for (const k of ks) {
      const w = layout(opt(base, { k, seed: 1847 }));
      const o = opt(base, {
        k, seed: 1847, teams: 15, years: 1, policy: 'free',
        local: 1, skill: 1, sub: 1,
      });
      const r = run(o, w);
      if (!ref) ref = r;
      else {
        for (const key of needKeys) {
          check(close(r[key], ref[key], 1e-8), 'зависимость от k при sub=1: ' + key);
        }
      }
    }
    check(ref !== null, 'нет прогона sub=1');
  });

  add('invariants', () => {
    const w = layout(opt(base, { k: 20, seed: 11903 }));
    const o = opt(base, {
      k: 20, seed: 11903, teams: 30, years: 2, policy: 'free',
      local: 1, skill: 1, sub: 0.35,
    });
    const r = run(o, w);
    for (const key of needKeys) {
      check(typeof r[key] === 'number' && Number.isFinite(r[key]), 'нечисловое поле ' + key);
    }
    check(r.stockError < 1e-6, 'баланс запаса');
    check(r.cashError < 1e-6, 'баланс кассы');
    check(r.minStock >= 0, 'отрицательный остаток');
    check(r.topShare >= 0 && r.topShare <= 1, 'доля вне диапазона');
    check(r.active >= 0 && r.active <= 30, 'активные вне диапазона');
    check(r.viable >= 0 && r.viable <= r.active, 'жизнеспособные вне диапазона');
    check(r.localSold <= r.localOrders + 1e-6, 'местные продажи больше заказов');
    check(close(r.profit, r.revenue - r.costs, 1e-6), 'прибыль не равна разности');
    check(close(r.extracted, r.sold + r.lost + r.discarded, 1e-5), 'баланс груза');
    check(r.sold <= r.extracted + 1e-9, 'продано больше добытого');
    check(r.captainDeep <= r.captainTrips, 'глубина больше рейсов капитана');
  });

  if (passed.length < 12) throw Error('мало проверок: ' + passed.length);
  if (new Set(passed).size !== passed.length) throw Error('имена проверок не уникальны');
  return passed;
};
