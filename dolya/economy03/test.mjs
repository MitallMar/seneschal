import { run } from './sim.mjs';

export const test = (layout, base) => {
  const names = [];
  const near = (a, b, tol = 1e-6) => Math.abs(a - b) <= tol;
  const ok = (name, cond, info = '') => {
    if (!cond) throw new Error('проверка не прошла: ' + name + (info ? ' — ' + info : ''));
    names.push(name);
  };
  const copyWorld = (w) => ({
    sites: (w && Array.isArray(w.sites) ? w.sites : []).map((s) => ({ ...s })),
    weights: w && Array.isArray(w.weights) ? w.weights.slice() : (w && w.weights ? { ...w.weights } : [])
  });
  const baseO = { ...(base || {}) };
  const world20 = () => copyWorld(layout({ k: 20 }));
  const custom = (sites, weights) => ({ sites: sites.map((s) => ({ ...s })), weights: weights.slice() });
  const runOne = (over = {}, worldArg = null) => {
    const o = { ...baseO, ...over };
    const w = worldArg ? copyWorld(worldArg) : world20();
    return run(o, w);
  };
  const sumMonthly = (res, key) => res.monthly.reduce((s, m) => s + m[key], 0);
  const materialOk = (m) => near(m.harvested, m.raw + m.inputs + m.exported + m.wasted + m.inventory, 1e-5);

  // 1. Стартовая касса и простая жизнь без участков.
  {
    const ew = custom([], []);
    const r0 = runOne({ teams: 3, months: 0, reserve: 4, living: 25, exit: 0 }, ew);
    ok('касса: старт reserve*living+30',
      near(r0.metrics.balance, 3 * (4 * 25 + 30), 1e-9) && r0.monthly.length === 0,
      'balance=' + r0.metrics.balance);
    const r1 = runOne({ teams: 3, months: 1, reserve: 4, living: 25, exit: 0, budget: 0, exportRate: 0 }, ew);
    ok('простой: жизнь списывается, рейс не оплачен',
      near(r1.metrics.balance, 3 * (4 * 25 + 30 - 25), 1e-9) &&
      r1.metrics.trips === 0 && r1.metrics.travel === 0 &&
      near(r1.metrics.upkeep, 75, 1e-9) && r1.metrics.alive === 3,
      'balance=' + r1.metrics.balance + ' upkeep=' + r1.metrics.upkeep);
  }

  // 2. Простой при плохой ожидаемой выручке, хотя участок есть.
  {
    const w = custom([{ id: 0, f: 0, zone: 0, good: 0, growth: 0, cap: 10, price: 1 }], [1]);
    const r = runOne({ teams: 1, months: 1, adaptive: 1, exit: 0, budget: 0, exportRate: 0,
      reserve: 2, living: 24, store: 0, shop: 0, seed: 1847 }, w);
    ok('простой: плохая ожидаемая выручка останавливает поход',
      r.metrics.trips === 0 && r.metrics.travel === 0 && r.metrics.harvested === 0 &&
      near(r.metrics.upkeep, 24, 1e-9) && near(r.metrics.balance, 78 - 24, 1e-9));
  }

  // 3. Рейс не оплачивается при нехватке денег.
  {
    const w = custom([{ id: 0, f: 0, zone: 6, good: 0, growth: 0, cap: 10, price: 90 }], [1]);
    const r = runOne({ teams: 1, adaptive: 0, exit: 1, reserve: 0, living: 1,
      months: 2, budget: 1800, exportRate: 0, store: 0, shop: 0, seed: 1847 }, w);
    ok('касса: рейс не оплачивается без денег',
      r.metrics.trips === 0 && r.metrics.travel === 0 && r.metrics.alive === 1 &&
      near(r.metrics.balance, 30 - 2, 1e-9), 'trips=' + r.metrics.trips);
  }

  // 4. Исчерпание кассы: долг фиксируется, приоритет выше смены дела.
  {
    const ew = custom([], []);
    const r = runOne({ teams: 1, exit: 1, reserve: 0, living: 40, review: 1,
      months: 2, budget: 0, exportRate: 0 }, ew);
    ok('выход: исчерпание кассы фиксирует долг и приоритет',
      r.metrics.broke === 1 && r.metrics.changed === 0 && r.metrics.alive === 0 &&
      near(r.metrics.balance, -10, 1e-9) && r.monthly[0].broke === 1 &&
      r.monthly[1].broke === 0, 'balance=' + r.metrics.balance);
  }

  // 5. Добровольная смена дела только после полного окна review.
  {
    const ew = custom([], []);
    const r = runOne({ teams: 1, exit: 1, reserve: 2, living: 24, review: 3,
      months: 3, budget: 0, exportRate: 0 }, ew);
    ok('смена дела: полное окно review перед уходом',
      r.monthly[0].alive === 1 && r.monthly[1].alive === 1 && r.monthly[2].alive === 0 &&
      r.metrics.changed === 1 && r.metrics.broke === 0 &&
      near(r.metrics.balance, 6, 1e-9), 'alive=' + JSON.stringify(r.monthly.map((m) => m.alive)));
    const r2 = runOne({ teams: 1, exit: 1, reserve: 4, living: 24, review: 2,
      months: 2, budget: 0, exportRate: 0 }, ew);
    ok('смена дела: запас не даёт уйти при убытке',
      r2.metrics.alive === 1 && r2.metrics.changed === 0 && r2.metrics.broke === 0);
  }

  // 6. Контроль exit=0: долг и рейсы в долг без предела.
  {
    const r = runOne({ teams: 3, months: 4, exit: 0, adaptive: 0, reserve: 0, living: 24,
      budget: 0, exportRate: 0, shop: 0, store: 0, seed: 1847 });
    const m = r.metrics;
    ok('контроль exit=0: отрицательная касса и рейсы в долг',
      m.alive === 3 && m.broke === 0 && m.changed === 0 && m.trips === 12 &&
      m.travel > 0 && m.balance < 0 &&
      near(m.balance, 3 * 30 - m.travel - m.upkeep - m.rent, 1e-6) &&
      near(m.upkeep, 3 * 4 * 24, 1e-9), 'balance=' + m.balance);
  }

  // 7. Нулевой спрос.
  {
    const r = runOne({ teams: 6, months: 3, exit: 0, adaptive: 0, budget: 0,
      exportRate: 0, shop: 0, store: 0, seed: 1847 });
    const m = r.metrics;
    ok('покупатели: нулевой спрос не платит и не удваивает',
      m.rawCash === 0 && m.inputCash === 0 && m.finalCash === 0 &&
      m.exportCash === 0 && m.raw === 0 && m.inputs === 0 && m.goods === 0 &&
      m.exported === 0 && m.merchantNet === 0 && m.harvested > 0 &&
      near(m.surplus, m.harvested, 1e-5) && near(m.wasted, m.harvested, 1e-5) &&
      m.inventory === 0 && materialOk(m), 'harvested=' + m.harvested);
  }

  // 8. Конкуренция за запас участка.
  {
    const w = custom([{ id: 0, f: 0, zone: 0, good: 0, growth: 0, cap: 5, price: 90 }], [1]);
    const r10 = runOne({ teams: 10, months: 1, exit: 0, adaptive: 0, store: 0,
      shop: 0, budget: 1800, exportRate: 0, seed: 1847 }, w);
    const r2 = runOne({ teams: 2, months: 1, exit: 0, adaptive: 0, store: 0,
      shop: 0, budget: 1800, exportRate: 0, seed: 1847 }, w);
    const h10 = r10.metrics.harvested;
    const h2 = r2.metrics.harvested;
    const cons10 = Math.abs(h10 - (r10.metrics.raw + r10.metrics.inputs +
      r10.metrics.exported + r10.metrics.wasted + r10.metrics.inventory));
    ok('конкуренция: запас участка делится между отрядами',
      h10 > 0 && h10 <= 5 + 1e-9 && h2 > 0 && h10 > h2 &&
      h10 / 10 < h2 / 2 && cons10 <= 1e-5,
      'h10=' + h10 + ' h2=' + h2 + ' cons=' + cons10 +
      ' raw=' + r10.metrics.raw + ' waste=' + r10.metrics.wasted +
      ' inv=' + r10.metrics.inventory);
  }

  // 9. Полное замещение не зависит от числа сортов.
  {
    const runs = [];
    for (const k of [5, 20, 80]) {
      const w = copyWorld(layout({ k }));
      const o = { ...baseO, seed: 1847, teams: 10, months: 10, sub: 1, store: 1,
        exportRate: 0.6, exit: 0, adaptive: 1, mix: 1, shop: 1, budget: 1800,
        living: 24, reserve: 6, review: 3, lag: 2, discount: 0.7 };
      runs.push(run(o, w));
    }
    let same = true;
    const keys = Object.keys(runs[0].metrics);
    for (let ri = 1; ri < runs.length; ri++) {
      for (const key of keys) {
        if (!near(runs[ri].metrics[key], runs[0].metrics[key], 1e-7)) same = false;
      }
      for (let mi = 0; mi < runs[0].monthly.length; mi++) {
        const a = runs[0].monthly[mi];
        const b = runs[ri].monthly[mi];
        for (const key of Object.keys(a)) {
          if (!near(a[key], b[key], 1e-7)) same = false;
        }
      }
    }
    ok('замещение: sub=1 совпадает для 5/20/80', same);
  }

  // 10. Нулевая замена точна, полная не пускает чужое семейство.
  {
    const w = custom([
      { id: 0, f: 0, zone: 0, good: 0, growth: 0, cap: 0, price: 90 },
      { id: 1, f: 0, zone: 0, good: 1, growth: 0, cap: 10, price: 90 }
    ], [1, 0]);
    const common = { seed: 1847, teams: 52, months: 1, exit: 0, adaptive: 0,
      store: 0, shop: 0, budget: 1800, exportRate: 0, mix: 1 };
    const r0 = runOne({ ...common, sub: 0 }, w);
    const r1 = runOne({ ...common, sub: 1 }, w);
    ok('замещение: sub=0 только точный сорт, sub=1 заменяет внутри семейства',
      r0.metrics.rawCash === 0 && r0.metrics.raw === 0 &&
      r1.metrics.rawCash > 0 && r1.metrics.raw > 0,
      'rawCash0=' + r0.metrics.rawCash + ' rawCash1=' + r1.metrics.rawCash);
  }

  // 11. Неполный комплект рецепта.
  {
    const w = custom([{ id: 0, f: 0, zone: 0, good: 0, growth: 100, cap: 500, price: 90 }], [1]);
    const r = runOne({ teams: 20, months: 2, exit: 0, adaptive: 0, store: 0,
      shop: 1, budget: 1800, sub: 0.35, mix: 1, exportRate: 0, seed: 1847 }, w);
    ok('рецепт: неполный комплект не даёт изделий',
      r.metrics.goods === 0 && r.metrics.inputs === 0 &&
      r.metrics.inputCash === 0 && r.metrics.finalCash === 0 &&
      r.metrics.raw > 0, 'goods=' + r.metrics.goods);
  }

  // 12. Комплект, обработка и цена изделия.
  {
    const w = custom([
      { id: 0, f: 0, zone: 0, good: 0, growth: 100, cap: 500, price: 90 },
      { id: 1, f: 1, zone: 0, good: 1, growth: 100, cap: 500, price: 105 }
    ], [1, 1]);
    const r = runOne({ teams: 60, months: 2, exit: 0, adaptive: 0, store: 0,
      shop: 1, budget: 1800, sub: 0.35, mix: 1, exportRate: 0, seed: 1847 }, w);
    const m = r.metrics;
    ok('производство: комплект, замена и оплата обработки',
      m.goods > 0 && m.inputs > 0 && m.inputCash > 0 && m.craftCash > 0 &&
      m.finalCash > m.inputCash &&
      near(m.finalCash, m.inputCash + m.craftCash, 1e-6) &&
      m.rawCash + m.finalCash <= 1800 * 2 + 1e-5 &&
      m.rawCash + m.inputCash <= 0.7 * 1800 * 2 + 1e-5 &&
      materialOk(m), 'goods=' + m.goods + ' final=' + m.finalCash);
  }

  // 13. Предел мастерской.
  {
    const w = custom([
      { id: 0, f: 0, zone: 0, good: 0, growth: 0, cap: 1000, price: 90 },
      { id: 1, f: 1, zone: 0, good: 1, growth: 0, cap: 1000, price: 105 },
      { id: 2, f: 2, zone: 0, good: 2, growth: 0, cap: 1000, price: 125 },
      { id: 3, f: 3, zone: 0, good: 3, growth: 0, cap: 1000, price: 155 }
    ], [1, 1, 1, 1]);
    const months = 2;
    const r = runOne({ teams: 200, months, exit: 0, adaptive: 0, store: 0,
      shop: 1, budget: 100000, sub: 1, mix: 1, exportRate: 0, seed: 1847 }, w);
    const capMax = (6 + 4) * months;
    ok('мастерская: предел месячной мощности',
      r.metrics.goods <= capMax + 1e-5 && near(r.metrics.goods, capMax, 1e-5),
      'goods=' + r.metrics.goods);
  }

  // 14. Бюджет shop=1: 70/30 и отсутствие удвоения.
  {
    const w = custom([
      { id: 0, f: 0, zone: 0, good: 0, growth: 100, cap: 500, price: 90 },
      { id: 1, f: 1, zone: 0, good: 1, growth: 100, cap: 500, price: 105 }
    ], [1, 1]);
    const common = { teams: 60, months: 2, exit: 0, adaptive: 0, store: 0,
      mix: 1, sub: 0.35, exportRate: 0, seed: 1847 };
    const r0 = runOne({ ...common, shop: 0, budget: 1800 }, w);
    const r1 = runOne({ ...common, shop: 1, budget: 1800 }, w);
    ok('покупатели: shop=1 доли бюджета 70/30 без удвоения',
      r0.metrics.finalCash === 0 && r0.metrics.goods === 0 &&
      r0.metrics.rawCash <= 1800 * 2 + 1e-5 &&
      r1.metrics.finalCash > r1.metrics.inputCash &&
      near(r1.metrics.finalCash, r1.metrics.inputCash + r1.metrics.craftCash, 1e-6) &&
      r1.metrics.rawCash + r1.metrics.finalCash <= 1800 * 2 + 1e-5 &&
      r1.metrics.rawCash + r1.metrics.inputCash <= 0.7 * 1800 * 2 + 1e-5,
      'raw+final=' + (r1.metrics.rawCash + r1.metrics.finalCash));
  }

  // 15. shop=2: отдельные новые заказы.
  {
    const w = custom([
      { id: 0, f: 0, zone: 0, good: 0, growth: 100, cap: 500, price: 90 },
      { id: 1, f: 1, zone: 0, good: 1, growth: 100, cap: 500, price: 105 }
    ], [1, 1]);
    const r2 = runOne({ teams: 60, months: 2, exit: 0, adaptive: 0, store: 0,
      shop: 2, budget: 1800, mix: 1, sub: 0.35, exportRate: 0, seed: 1847 }, w);
    const m = r2.metrics;
    ok('покупатели: shop=2 отдельные новые заказы',
      m.goods > 0 && m.finalCash > m.inputCash &&
      near(m.finalCash, m.inputCash + m.craftCash, 1e-6) &&
      m.rawCash + m.finalCash <= 1.3 * 1800 * 2 + 1e-5 &&
      m.rawCash + m.inputCash <= 1800 * 2 + 1e-5,
      'outlay=' + (m.rawCash + m.finalCash));
  }

  // 16. Склад: старение, порча, аренда, вместимость.
  {
    const w = custom([{ id: 0, f: 0, zone: 0, good: 0, growth: 100, cap: 100, price: 90 }], [1]);
    const common = { teams: 4, months: 5, exit: 0, adaptive: 0, shop: 0,
      budget: 90, exportRate: 0, mix: 1, sub: 0.35, seed: 1847 };
    const r3 = runOne({ ...common, store: 3 }, w);
    const r0 = runOne({ ...common, store: 0 }, w);
    const m3 = r3.metrics;
    ok('склад: старение, порча, аренда и вместимость',
      m3.rent > 0 && m3.agedSold > 0 && m3.spoilage > 0 && m3.overflow > 0 &&
      m3.inventory > 0 && m3.inventory <= 4 * 2 + 1e-9 &&
      m3.wasted > 0 && materialOk(m3) &&
      r0.metrics.inventory === 0 && r0.metrics.rent === 0 &&
      r0.metrics.agedSold === 0 && r0.metrics.wasted > 0,
      'inv=' + m3.inventory + ' overflow=' + m3.overflow + ' aged=' + m3.agedSold);
  }

  // 17. Нулевой вывоз.
  {
    const r = runOne({ teams: 8, months: 4, exit: 0, adaptive: 0, store: 2,
      budget: 300, exportRate: 0, seed: 1847 });
    ok('вывоз: нулевой вывоз и нулевой merchantNet',
      r.metrics.exported === 0 && r.metrics.exportCash === 0 &&
      r.metrics.merchantNet === 0 && r.metrics.merchantRevenue === 0 &&
      r.metrics.exportTransport === 0 && r.metrics.surplus > 0);
  }

  // 18. Лаг вывоза.
  {
    const r = runOne({ teams: 15, months: 6, exit: 0, adaptive: 0, store: 0,
      shop: 0, budget: 300, exportRate: 0.6, lag: 3, discount: 0.7,
      mix: 1, sub: 0.35, seed: 1847 });
    let earlyZero = true;
    for (let t = 0; t < 3; t++) if (r.monthly[t].exported !== 0) earlyZero = false;
    let capOk = true;
    for (let t = 3; t < 6; t++) {
      const lim = 0.6 * r.monthly[t - 3].surplus + 1e-6;
      if (r.monthly[t].exported > lim + 1e-7) capOk = false;
      if (r.monthly[t].exported > r.monthly[t].surplus + 1e-7) capOk = false;
    }
    ok('вывоз: лаг и предел exportRate* surplus(t-lag)',
      earlyZero && capOk && r.metrics.exported > 0 &&
      r.monthly[3].exported > 0 &&
      near(sumMonthly(r, 'exported'), r.metrics.exported, 1e-9),
      'exported=' + r.metrics.exported);
  }

  // 19. Исчезновение избытка и затухание вывоза.
  {
    const w = custom([{ id: 0, f: 0, zone: 0, good: 0, growth: 0, cap: 5, price: 90 }], [1]);
    const r = runOne({ teams: 4, months: 6, exit: 0, adaptive: 0, store: 3,
      shop: 0, budget: 0, exportRate: 0.6, lag: 2, discount: 0.7,
      mix: 1, sub: 0.35, seed: 1847 }, w);
    ok('вывоз: исчезновение избытка гасит поток',
      r.monthly[0].exported === 0 && r.monthly[1].exported === 0 &&
      r.monthly[2].exported > 0 &&
      r.monthly[4].exported === 0 && r.monthly[5].exported === 0 &&
      r.metrics.exported > 0 && materialOk(r.metrics),
      'exported by month=' + JSON.stringify(r.monthly.map((x) => x.exported)));
  }

  // 20. Невыгодная перевозка.
  {
    const w = custom([{ id: 0, f: 0, zone: 0, good: 0, growth: 100, cap: 100, price: 90 }], [1]);
    const r = runOne({ teams: 4, months: 4, exit: 0, adaptive: 0, store: 3,
      shop: 0, budget: 0, exportRate: 1, lag: 1, discount: 1.1,
      mix: 1, sub: 0.35, seed: 1847 }, w);
    ok('вывоз: при отрицательной марже купцы не едут',
      r.metrics.exported === 0 && r.metrics.exportCash === 0 &&
      r.metrics.merchantNet === 0 && r.metrics.surplus > 0);
  }

  // 21. Выкуп добавляет деньги городу и платит купцам.
  {
    const w = custom([{ id: 0, f: 0, zone: 0, good: 0, growth: 100, cap: 100, price: 90 }], [1]);
    const common = { teams: 4, months: 4, exit: 0, adaptive: 0, store: 0,
      shop: 0, budget: 0, lag: 1, discount: 0.7, mix: 1, sub: 0.35, seed: 1847 };
    const rNo = runOne({ ...common, exportRate: 0 }, w);
    const rYes = runOne({ ...common, exportRate: 0.6 }, w);
    const m = rYes.metrics;
    ok('вывоз: выкуп добавляет деньги и кормит купцов',
      m.exported > 0 && m.exportCash > 0 && m.merchantNet > 0 &&
      near(m.exportCash, 0.7 * 90 * m.exported, 1e-5) &&
      near(m.merchantNet, m.merchantRevenue - m.exportCash - m.exportTransport, 1e-5) &&
      near(rYes.metrics.balance - rNo.metrics.balance, m.exportCash, 1e-5) &&
      m.exportBuyRatio >= 0 && m.exportBuyRatio <= 1 + 1e-9,
      'delta=' + (rYes.metrics.balance - rNo.metrics.balance) + ' cash=' + m.exportCash);
  }

  // 22. Воспроизводимость и неизменность входа.
  {
    const o = { ...baseO, seed: 1847, teams: 12, months: 10, exit: 0,
      adaptive: 1, sub: 0.35, store: 3, shop: 1, exportRate: 0.6,
      lag: 2, discount: 0.7, mix: 1 };
    const w1 = world20();
    const w2 = world20();
    const beforeO = JSON.stringify(o);
    const beforeW = JSON.stringify(w1);
    const a = run(o, w1);
    const b = run(o, w2);
    ok('воспроизводимость: повторный прогон и неизменность входа',
      JSON.stringify(a) === JSON.stringify(b) &&
      JSON.stringify(o) === beforeO &&
      JSON.stringify(w1) === beforeW,
      'различаются результаты');
  }

  const unique = new Set(names);
  if (names.length < 16 || unique.size !== names.length) {
    throw new Error('набор проверок неполон: ' + names.length + '/' + unique.size);
  }
  return names.slice();
};
