import { run } from './sim.mjs';

function need(cond, msg) {
  if (!cond) throw new Error(msg);
}

function make(plan, base, patch, tweak) {
  const o = { ...base, ...patch };
  const p = plan(o);
  if (tweak) tweak(p, o);
  return { o, p, r: run(o, p) };
}

function svcIndex(p, id) {
  return p.services.indexOf(id);
}

export function test(plan, base) {
  const names = [];
  const ok = (name, fn) => {
    if (typeof name !== 'string' || name.length === 0 || names.includes(name)) throw new Error('duplicate or empty test name');
    fn();
    names.push(name);
  };
  const seed = 1847;
  const baseMonths = { seed, months: 24, tag: 'main' };

  const main = make(plan, base, baseMonths);
  const rm = main.r;
  const pm = main.p;

  ok('баланс-запасов', () => {
    const m = rm.metrics;
    need(m.stockError < 1e-6, 'stock ledger discrepancy');
    need(Math.abs(m.harvested - (m.raw + m.inputs + m.exported + m.wasted + m.inventory)) < 1e-5, 'stock identity');
    for (const x of [m.harvested, m.raw, m.inputs, m.exported, m.wasted, m.inventory]) need(Number.isFinite(x), 'stock field');
  });

  ok('баланс-денег', () => {
    const m = rm.metrics;
    need(m.cashError < 1e-6, 'team cash discrepancy');
    need(Math.abs(m.endCash - (m.startCash + m.entrantCash + m.localCash + m.exportCash - m.fees - m.expenses)) < 1e-4, 'cash identity');
    need(m.entrantCash >= 0 && m.expenses >= 0 && m.localCash >= 0 && m.exportCash >= 0 && m.fees >= 0, 'cash signs');
  });

  ok('баланс-касс', () => {
    const m = rm.metrics;
    need(m.businessError < 1e-6, 'business cash discrepancy');
    for (const snap of rm.snapshots) {
      need(snap.services.length === 8, 'service count');
      for (const s of snap.services) {
        for (const key of ['count', 'premium', 'staff', 'capacity', 'want', 'served', 'high', 'highServed', 'open', 'close', 'profit']) {
          need(Number.isFinite(s[key]), `non-finite ${key}`);
        }
      }
    }
  });

  ok('одинаковый-старт', () => {
    const a = make(plan, base, { seed, months: 12, split: 0, entry: 0, dynamic: 0 });
    const b = make(plan, base, { seed, months: 12, split: 1, entry: 0, dynamic: 0 });
    need(Math.abs(a.r.metrics.startCash - b.r.metrics.startCash) < 1e-9, 'start cash differs by split');
    need(a.r.metrics.startCash > 0, 'start cash');
    need(a.r.metrics.cashError < 1e-6 && b.r.metrics.cashError < 1e-6, 'split cash errors');
  });

  ok('экспорт-лаг', () => {
    const rr = make(plan, base, { seed, local: 0, exportRate: 0.6, lag: 3, entry: 0, dynamic: 0, taste: 0, reserve: 24, months: 8 }).r;
    need(rr.monthly.length === 8, 'monthly length');
    for (let i = 0; i < 3; i++) need(rr.monthly[i].exports === 0, 'export before lag');
    need(rr.monthly[3].exports > 0, 'export after lag');
    need(rr.metrics.exportCash > 0, 'export cash after lag');
  });

  ok('плохая-дорога', () => {
    const rr = make(plan, base, { seed, freight: 800, local: 0, exportRate: 0.6, entry: 0, dynamic: 0, taste: 0, reserve: 24, months: 12 }).r;
    need(rr.metrics.exported === 0, 'bad road exported');
    need(rr.metrics.exportCash === 0, 'bad road export cash');
    need(rr.metrics.merchantNet === 0, 'bad road merchant result');
  });

  ok('блокада-дороги', () => {
    const rr = make(plan, base, { seed, shock: 1, local: 0, exportRate: 0.6, lag: 2, entry: 0, dynamic: 0, taste: 0, reserve: 60, months: 76 }).r;
    for (let m = 61; m <= 72; m++) need(rr.monthly[m - 1].exports === 0, 'export during blockade');
    need(rr.monthly[72].exports > 0, 'no recovery after blockade');
    let before = 0;
    for (let m = 1; m <= 60; m++) before += rr.monthly[m - 1].exports;
    need(before > 0, 'no trade before blockade');
  });

  ok('склад-хранение', () => {
    const rr = make(plan, base, { seed, local: 0, exportRate: 0, store: 3, entry: 0, dynamic: 0, taste: 0, reserve: 24, months: 2 }).r;
    const m = rr.metrics;
    need(rr.monthly[0].surplus > 10 + 1e-6, 'surplus below depot capacity');
    need(m.inventory > 0 && m.inventory <= 10 + 1e-6, 'stored amount');
    need(m.wasted > 0, 'no overflow waste');
    need(m.stockError < 1e-6, 'storage stock error');
  });

  ok('склад-ноль', () => {
    const rr = make(plan, base, { seed, local: 0, exportRate: 0, store: 0, entry: 0, dynamic: 0, taste: 0, reserve: 24, months: 2 }).r;
    const m = rr.metrics;
    need(m.inventory < 1e-8, 'inventory carried with zero storage');
    need(m.exported === 0 && m.raw === 0 && m.inputs === 0, 'unexpected disposal channel');
    need(Math.abs(m.wasted - m.harvested) < 1e-5, 'zero-storage balance');
  });

  const recipeTweak = p => {
    p.veins = Array.from({ length: 80 }, (_, i) => {
      const spec = [
        { family: 0, good: 0, zone: 0 },
        { family: 1, good: 4, zone: 0 },
        { family: 3, good: 12, zone: 0 }
      ][i % 3];
      return { id: i, family: spec.family, good: spec.good, zone: spec.zone, cap: 50, growth: 20 };
    });
  };

  ok('рецепты-сырьё', () => {
    const a = make(plan, base, { seed, taste: 0, local: 1, craft: 1, entry: 0, dynamic: 0, months: 12 }, recipeTweak).r;
    const b = make(plan, base, { seed, taste: 0, local: 1, craft: 0, entry: 0, dynamic: 0, months: 12 }, recipeTweak).r;
    need(a.metrics.inputs > 0, 'no raw inputs for recipes');
    need(a.metrics.raw > 0, 'no raw shop sales');
    need(b.metrics.inputs === 0, 'craft=0 still buys inputs');
    need(b.metrics.raw > a.metrics.raw, 'craft=0 did not free the raw budget');
    const snap = a.snapshots[3];
    const forge = snap.services[svcIndex(pm, 'forge')];
    const alch = snap.services[svcIndex(pm, 'alchemy')];
    need(forge.served > 0 && forge.want > 0, 'forge did not serve orders');
    need(alch.served > 0 && alch.want > 0, 'alchemy did not serve orders');
  });

  ok('замена-сорта', () => {
    const onlyOne = p => {
      p.veins = Array.from({ length: 80 }, (_, i) => ({ id: i, family: 0, good: 1, zone: 0, cap: 50, growth: 20 }));
    };
    const noSub = make(plan, base, { seed, taste: 0, local: 1, craft: 1, sub: 0, entry: 0, dynamic: 0, months: 6 }, onlyOne).r;
    const withSub = make(plan, base, { seed, taste: 0, local: 1, craft: 1, sub: 1, entry: 0, dynamic: 0, months: 6 }, onlyOne).r;
    need(noSub.metrics.inputs === 0, 'substitution happened at sub=0');
    need(withSub.metrics.inputs > 0, 'no substitution at sub=1');
    need(withSub.metrics.stockError < 1e-6, 'substitution stock error');
  });

  ok('двойная-продажа', () => {
    const snap = rm.snapshots[3];
    let sawHigh = false;
    for (const s of snap.services) {
      need(s.served <= s.want + 1e-4, 'served above want');
      need(s.high <= s.want + 1e-4, 'high above want');
      need(s.highServed <= s.high + 1e-4, 'highServed above high');
      need(s.highServed <= s.served + 1e-4, 'highServed above served');
      need(s.premium <= s.count + 1e-9, 'premium above count');
      if (s.high > 0) sawHigh = true;
    }
    need(sawHigh, 'no premium demand under taste=1');
  });

  ok('приход-задержка', () => {
    const wideShop = p => { p.sites[svcIndex(p, 'shop')] = 20; };
    const rr = make(plan, base, { seed, local: 4, entry: 4, yieldScale: 2, growth: 1.5, months: 10, dynamic: 0, taste: 0 }, wideShop).r;
    need(rr.monthly[0].entered === 0 && rr.monthly[1].entered === 0, 'entry without news delay');
    let entered = 0;
    for (const row of rr.monthly) entered += row.entered;
    need(entered > 0, 'no entry despite strong economy');
    let teams = 10;
    for (const row of rr.monthly) {
      need(row.teams === teams + row.entered - row.exited, 'team count mismatch');
      teams = row.teams;
    }
  });

  ok('уход-без-средств', () => {
    const rr = make(plan, base, { seed, entry: 0, local: 0, exportRate: 0, reserve: 2, months: 24, dynamic: 0, taste: 0 }).r;
    let exited = 0;
    for (const row of rr.monthly) exited += row.exited;
    need(exited > 0, 'no exit after funds ran out');
    need(rr.monthly[rr.monthly.length - 1].teams < 10, 'teams did not fall');
    need(rr.metrics.cashError < 1e-6, 'exit cash error');
  });

  const noGuestSizes = p => {
    p.sizes = new Array(10).fill(7);
    p.prices.bed = 0.5;
  };

  ok('возврат-группой', () => {
    const rr = make(plan, base, { seed, guests: 0, entry: 0, dynamic: 0, taste: 0, local: 0, exportRate: 0, store: 0, reserve: 24, months: 6 }, noGuestSizes).r;
    let saw = false;
    for (const row of rr.monthly) {
      need(row.seekers === 70, 'group people changed');
      const k = row.peakBeds / 7;
      need(Math.abs(k - Math.round(k)) < 1e-7, 'partial group in a night');
      if (row.peakBeds > 0) saw = true;
    }
    need(saw, 'no nightly group return');
  });

  ok('наём-дома', () => {
    const home = p => { p.sizes = [10]; };
    const a = make(plan, base, { seed, guests: 0, entry: 0, dynamic: 0, taste: 0, local: 0, exportRate: 0, store: 0, reserve: 12, months: 3 }, home).r;
    const b = make(plan, base, { seed, guests: 0, entry: 0, dynamic: 0, taste: 0, local: 0, exportRate: 0, store: 0, reserve: 12, months: 3 },
      p => { p.sizes = [10]; p.prices.bed = 0.5; }).r;
    for (const row of a.monthly) need(row.peakBeds === 0, 'house did not remove inn demand');
    let sawB = false;
    for (const row of b.monthly) if (row.peakBeds > 0) sawB = true;
    need(sawB, 'no demand without house');
    need(a.metrics.expenses > b.metrics.expenses + 50, 'lease cost not visible');
  });

  ok('пик-коек', () => {
    const rr = make(plan, base, { seed, guests: 0, entry: 0, dynamic: 0, taste: 0, local: 0, exportRate: 0, store: 0, reserve: 24, months: 6 }, noGuestSizes).r;
    let sawPeak = false;
    for (const row of rr.monthly) {
      if (row.peakBeds > row.seekers / 3 + 1e-6) sawPeak = true;
    }
    need(sawPeak, 'peak did not exceed the monthly average');
  });

  ok('тихие-места', () => {
    const rr = make(plan, base, { seed, guests: 6, entry: 0, dynamic: 0, taste: 1, local: 1, months: 6 }).r;
    const inn = rr.snapshots[2].services[svcIndex(pm, 'inn')];
    need(inn.high > inn.highServed + 1e-6, 'no shortage of quiet rooms');
    need(inn.served > inn.highServed + 1e-6, 'replacement service not counted');
    need(inn.served < inn.capacity * 30 * 6 * 0.9, 'all ordinary beds were full');
    need(inn.served <= inn.want + 1e-6, 'quiet replacement above demand');
  });

  ok('открытие-спроса', () => {
    const patch = { seed, local: 2, entry: 0, growth: 1.5, yieldScale: 1.4, months: 60, dynamic: 1, taste: 1 };
    const sprout = p => { p.sites[svcIndex(p, 'shop')] = 1; };
    const dyn = make(plan, base, patch, sprout).r;
    const fixed = make(plan, base, { ...patch, dynamic: 0 }, sprout).r;
    for (const s of dyn.snapshots[0].services) {
      need(s.open === 0 && s.close === 0, 'instant opening in month 1');
    }
    let opened = 0;
    for (const s of dyn.snapshots[6].services) opened += s.open;
    need(opened > 0, 'no opening after sustained demand');
    let fixedOpen = 0;
    for (const snap of fixed.snapshots) for (const s of snap.services) fixedOpen += s.open + s.close;
    need(fixedOpen === 0, 'fixed structure changed');
  });

  ok('разовый-наплыв', () => {
    const rr = make(plan, base, { seed, local: 4, entry: 4, yieldScale: 2, growth: 1.5, months: 3, dynamic: 1, taste: 1 }).r;
    for (const s of rr.snapshots[0].services) need(s.open === 0 && s.close === 0, 'single surge opened instantly');
    for (const s of rr.snapshots[1].services) need(s.open === 0 && s.close === 0, 'single surge opened by month 3');
  });

  ok('закрытие-точки', () => {
    const rr = make(plan, base, { seed, store: 0, entry: 0, dynamic: 1, taste: 0, local: 1, months: 12 });
    const depot = rr.r.snapshots[3].services[svcIndex(rr.p, 'depot')];
    const start = rr.p.sites[svcIndex(rr.p, 'depot')];
    need(depot.close > 0, 'chronically idle point did not close');
    need(depot.count < start, 'closed point remained in count');
    for (const s of rr.r.snapshots[0].services) need(s.close === 0, 'closure in month 1');
  });

  ok('платёжеспособность', () => {
    const rr = make(plan, base, { seed, local: 0, exportRate: 0, entry: 0, dynamic: 0, taste: 0, reserve: 6, months: 6 }).r;
    const m = rr.metrics;
    need(m.localCash === 0, 'local purchases at local=0');
    need(m.entrantCash === 0, 'entrance without source');
    need(m.expenses > 0, 'no spending');
    need(Math.abs(m.endCash - (m.startCash - m.expenses)) < 1e-4, 'spending not bounded by cash');
  });

  ok('повторяемость', () => {
    const a = make(plan, base, { ...baseMonths, months: 24 }).r;
    const b = make(plan, base, { ...baseMonths, months: 24 }).r;
    need(JSON.stringify(a.metrics) === JSON.stringify(b.metrics), 'metrics repeat');
    need(JSON.stringify(a.monthly) === JSON.stringify(b.monthly), 'monthly repeat');
    need(JSON.stringify(a.snapshots) === JSON.stringify(b.snapshots), 'snapshots repeat');
    need(a.story === b.story, 'story repeat');
  });

  ok('динамика-фикс', () => {
    const rr = make(plan, base, { seed, entry: 0, dynamic: 0, months: 24, tag: 'fixed' });
    for (const snap of rr.r.snapshots) {
      for (let i = 0; i < 8; i++) {
        const s = snap.services[i];
        need(s.count === rr.p.sites[i], 'fixed count changed');
        need(s.capacity === rr.p.sites[i] * rr.p.caps[i], 'fixed capacity changed');
        need(s.staff === rr.p.sites[i], 'fixed staff changed');
        need(s.premium === 0 && s.open === 0 && s.close === 0, 'fixed structure opened or closed');
      }
    }
  });

  ok('taste-ноль', () => {
    const rr = make(plan, base, { seed, entry: 0, dynamic: 1, taste: 0, months: 24, tag: 'simple' }).r;
    for (const snap of rr.snapshots) {
      for (const s of snap.services) {
        need(s.high === 0 && s.highServed === 0, 'premium demand at taste=0');
        need(s.premium === 0, 'premium point at taste=0');
      }
    }
  });

  ok('гости-ноль', () => {
    const common = { seed, entry: 0, dynamic: 0, taste: 1, local: 1, months: 12 };
    const none = make(plan, base, { ...common, guests: 0 }).r;
    const many = make(plan, base, { ...common, guests: 1 }).r;
    const mageIdx = svcIndex(pm, 'mage');
    const w0 = none.snapshots[3].services[mageIdx].want;
    const w1 = many.snapshots[3].services[mageIdx].want;
    need(w1 > w0 * 2, 'guests did not add external demand');
    need(none.metrics.stockError < 1e-6 && many.metrics.stockError < 1e-6, 'guest run balance');
  });

  need(names.length >= 18, 'fewer than 18 checks');
  return names;
}
