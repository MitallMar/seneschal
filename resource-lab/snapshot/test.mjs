import {
  run,
  getGeometry,
  makeBaseHistory,
  simulateHistory,
  MODEL
} from './sim.mjs';

export function test(map) {
  const passed = [];
  const ok = (name, cond, msg) => {
    if (!cond) throw new Error(name + ': ' + msg);
  };
  const geom = getGeometry(map);
  let quickA = null;

  {
    const name = 'доступность: вход, три русла и суша';
    ok(name, geom.entrance >= 0, 'нет входа');
    ok(name, geom.tiles[geom.entrance] === 1, 'вход не на полу');
    ok(name, geom.reachable[geom.entrance] === 1, 'вход недостижим');
    ok(name, geom.routes.length === 3, 'ожидались три спуска');
    for (const r of geom.routes) {
      ok(name, r.metres > 0 && r.cells.length > 0, 'пустое русло ' + r.target);
      const probes = [0, Math.floor(r.cells.length / 2), r.cells.length - 1];
      for (const i of probes) {
        const c = r.cells[i];
        ok(name, geom.tiles[c] === 1, 'русло не на суше');
        ok(name, geom.reachable[c] === 1, 'русло отрезано');
        ok(name, geom.offSteps[c] === 0, 'русло не привязано к дороге');
        ok(name, Number.isFinite(geom.distM[c]) && geom.distM[c] >= 0, 'нет дистанции русла');
      }
    }
    const base = makeBaseHistory(geom, 4242, 0);
    ok(name, base.deposits.length === MODEL.maxCandidates, 'неполная базовая история');
    for (const d of base.deposits) {
      ok(name, geom.tiles[d.cell] === 1, 'залежь не на полу');
      ok(name, geom.reachable[d.cell] === 1, 'залежь недостижима');
      ok(name, geom.offSteps[d.cell] >= 0 && Number.isFinite(d.distM), 'нет пути к залежи');
    }
    passed.push(name);
  }

  {
    const name = 'вода, стены, пропасти и разломы исключены';
    let nonFloor = 0;
    let water = 0;
    let rock = 0;
    let badReach = 0;
    for (let c = 0; c < geom.n; c++) {
      const m = geom.tiles[c];
      if (m !== 1) {
        nonFloor++;
        if (m === 2) water++;
        if (m === 0) rock++;
        if (geom.reachable[c]) badReach++;
      }
    }
    ok(name, nonFloor > 0, 'нет негости');
    ok(name, water > 0, 'нет воды на карте');
    ok(name, rock > 0, 'нет стен на карте');
    ok(name, badReach === 0, 'непроходимая клетка попала в достижимые');
    ok(name, geom.roadPool.length + geom.farPool.length > 0, 'пусты пулы суши');
    for (const pool of [geom.roadPool, geom.farPool]) {
      for (let i = 0; i < pool.length; i++) {
        const c = pool[i];
        ok(name, geom.tiles[c] === 1, 'в пуле не пол');
        ok(name, geom.reachable[c] === 1, 'в пуле недостижимая клетка');
        ok(name, geom.offSteps[c] >= 0, 'в пуле нет расстояния');
      }
    }
    passed.push(name);
  }

  {
    const name = 'базовые истории воспроизводимы и лежат на общей суше';
    const b1 = makeBaseHistory(geom, 2026, 5);
    const b2 = makeBaseHistory(geom, 2026, 5);
    const b3 = makeBaseHistory(geom, 2026, 6);
    const sig = b => b.deposits.map(d =>
      [d.cell, d.kind, d.maxUnits, d.route, d.corridorRoad].join(':')
    ).join('|');
    ok(name, sig(b1) === sig(b2), 'одно зерно дало разную закладку');
    ok(name, sig(b1) !== sig(b3), 'разные истории совпали');
    const used = new Set();
    for (const d of b1.deposits) {
      ok(name, !used.has(d.cell), 'две залежи на одной клетке');
      used.add(d.cell);
      ok(name, geom.tiles[d.cell] === 1 && geom.reachable[d.cell] === 1, 'закладка вне суши');
    }
    const probe = makeBaseHistory(geom, 2026, 7);
    const before = sig(probe);
    simulateHistory(geom, probe, {
      density: 1, regen: 0.20, rivals: 2, strategy: 'switch', relocation: 'move'
    }, 2026, 7, { detailed: true });
    ok(name, before === sig(probe), 'прогон изменил общую базовую закладку');
    passed.push(name);
  }

  {
    const name = 'контракт запуска и полнота сетки quick';
    quickA = run(map, 'quick', 4242);
    ok(name, quickA && typeof quickA === 'object', 'нет результата');
    ok(name, quickA.map_id === String(map.map_id), 'неверный map_id');
    const expectedRows =
      MODEL.densities.length * MODEL.regens.length * MODEL.rivals.length *
      MODEL.strategies.length * MODEL.relocations.length;
    ok(name, Array.isArray(quickA.rows) && quickA.rows.length === expectedRows, 'неполная сетка строк');
    ok(name, MODEL.fullSamples * expectedRows >= 20000, 'полная серия меньше 20000 историй');
    const keys = Object.keys(quickA.rows[0]).sort().join(',');
    const required = ['density', 'regen', 'rivals', 'strategy', 'relocation', 'rate', 'empty', 'samples'];
    for (const k of required) ok(name, keys.split(',').indexOf(k) >= 0, 'нет поля ' + k);
    const densities = new Set();
    const regens = new Set();
    const rivals = new Set();
    const strategies = new Set();
    const relocations = new Set();
    let sumSamples = 0;
    let sumTrips = 0;
    let sumDays = 0;
    for (const r of quickA.rows) {
      ok(name, Object.keys(r).sort().join(',') === keys, 'разные ключи строк');
      for (const k of required) {
        if (k === 'strategy' || k === 'relocation') {
          ok(name, typeof r[k] === 'string' && r[k].length > 0, 'пустое поле ' + k);
        } else {
          ok(name, typeof r[k] === 'number' && Number.isFinite(r[k]), 'нечисловое поле ' + k);
        }
      }
      ok(name, r.rate >= 0, 'отрицательная добыча');
      ok(name, r.empty >= 0 && r.empty <= 1, 'доля пустых вне 0..1');
      ok(name, Number.isInteger(r.samples) && r.samples > 0, 'плохое число историй строки');
      ok(name, Number.isInteger(r.trips) && r.trips > 0, 'нет походов');
      ok(name, Number.isInteger(r.days) && r.days === r.samples * MODEL.horizonDays, 'дни не сходятся');
      for (const k of Object.keys(r)) {
        if (typeof r[k] === 'number') ok(name, Number.isFinite(r[k]), 'нечисловое значение');
      }
      densities.add(r.density);
      regens.add(r.regen);
      rivals.add(r.rivals);
      strategies.add(r.strategy);
      relocations.add(r.relocation);
      sumSamples += r.samples;
      sumTrips += r.trips;
      sumDays += r.days;
    }
    ok(name, densities.size >= 3, 'меньше трёх плотностей');
    ok(name, regens.size >= 4 && regens.has(0), 'нужны контроль 0 и три темпа');
    let positiveRegens = 0;
    for (const v of regens) if (v > 0) positiveRegens++;
    ok(name, positiveRegens >= 3, 'меньше трёх положительных темпов');
    ok(name, rivals.size >= 3 && rivals.has(0), 'нужны три уровня соперников включая 0');
    ok(name, strategies.size >= 3, 'меньше трёх стратегий');
    ok(name, relocations.size >= 2, 'нужны на месте и перенос');
    ok(name, quickA.histories === sumSamples, 'histories не равно сумме samples');
    ok(name, quickA.trips === sumTrips, 'trips не равно сумме походов');
    ok(name, quickA.days === sumDays, 'days не равно сумме дней');
    ok(name, quickA.trips > quickA.histories, 'нет повторных походов');
    ok(name, quickA.days > 0, 'нет дней');
    ok(name, typeof quickA.summary === 'string' && quickA.summary.length > 20, 'пустая сводка');
    ok(name, typeof quickA.chart === 'string' && quickA.chart.length > 20, 'пустая диаграмма');
    passed.push(name);
  }

  {
    const name = 'без восстановления запас только убывает';
    const base = makeBaseHistory(geom, 2026, 3);
    const res = simulateHistory(geom, base, {
      density: 1, regen: 0, rivals: 1, strategy: 'switch', relocation: 'inplace'
    }, 2026, 3, { detailed: true });
    ok(name, Array.isArray(res.timeline) && res.timeline.length === MODEL.horizonDays + 1, 'нет ряда запаса');
    for (let i = 1; i < res.timeline.length; i++) {
      ok(name, res.timeline[i] <= res.timeline[i - 1] + 1e-6, 'запас вырос без восстановления');
    }
    ok(name, res.timeline[res.timeline.length - 1] < res.timeline[0] - 1e-6, 'запас не истощился');
    ok(name, res.metrics.recoveryCount === 0 && res.metrics.recoveryDays === 0, 'восстановление при темпе 0');
    ok(name, res.relocationEvents.length === 0, 'перенос при темпе 0');
    ok(name, res.metrics.finalStockG >= -1e-6, 'отрицательный запас');
    passed.push(name);
  }

  {
    const name = 'предел запаса при восполнении и переносе';
    for (const relocation of ['inplace', 'move']) {
      const base = makeBaseHistory(geom, 777, 1);
      const res = simulateHistory(geom, base, {
        density: 0.5, regen: 0.20, rivals: 2, strategy: 'switch', relocation
      }, 777, 1, { detailed: true });
      const initial = res.metrics.initialStockG;
      ok(name, initial > 0, 'нет начального запаса');
      let capSum = 0;
      for (const d of res.deposits) {
        ok(name, d.stockG >= -1e-6, 'отрицательный остаток ' + relocation);
        ok(name, d.stockG <= d.maxStockG + 1e-6, 'остаток выше предела ' + relocation);
        capSum += d.maxStockG;
      }
      ok(name, Math.abs(capSum - initial) <= 1e-4, 'предел запаса изменился');
      for (const v of res.timeline) {
        ok(name, v >= -1e-6 && v <= initial + 1e-4, 'общий запас превысил исходный');
      }
      let rose = false;
      for (let i = 1; i < res.timeline.length; i++) {
        if (res.timeline[i] > res.timeline[i - 1] + 1e-6) rose = true;
      }
      ok(name, rose, 'восполнение не наблюдалось ' + relocation);
    }
    passed.push(name);
  }

  {
    const name = 'конкуренция делит запас без двойной выдачи';
    const base = makeBaseHistory(geom, 909, 2);
    const p0 = {
      density: 1, regen: 0, rivals: 0, strategy: 'switch', relocation: 'inplace'
    };
    const p2 = {
      density: 1, regen: 0, rivals: 2, strategy: 'switch', relocation: 'inplace'
    };
    const r0 = simulateHistory(geom, base, p0, 909, 2, { detailed: true });
    const r2 = simulateHistory(geom, base, p2, 909, 2, { detailed: true });
    for (const res of [r0, r2]) {
      const m = res.metrics;
      const taken = m.squadGrams + m.rivalGrams;
      ok(name, taken <= m.initialStockG + 1e-4, 'выдано больше исходного запаса');
      ok(name, m.finalStockG >= -1e-6, 'запас ушёл в минус');
      ok(name, Math.abs((m.initialStockG - m.finalStockG) - taken) <= 1e-4, 'учёт выдачи не сходится');
      for (const d of res.deposits) {
        ok(name, d.stockG >= -1e-6 && d.stockG <= d.maxStockG + 1e-6, 'запас залежи вне предела');
      }
    }
    ok(name, r2.metrics.rivalGrams > 0, 'соперники ничего не взяли');
    ok(name, r2.metrics.rivalGrams < r2.metrics.initialStockG, 'соперники забрали весь запас');
    passed.push(name);
  }

  {
    const name = 'перенос на другую сушу без дублирования';
    let found = null;
    for (let h = 0; h < 20 && !found; h++) {
      const base = makeBaseHistory(geom, 2468, h);
      const res = simulateHistory(geom, base, {
        density: 0.5, regen: 0.20, rivals: 2, strategy: 'switch', relocation: 'move'
      }, 2468, h, { detailed: true });
      if (res.relocationEvents.length > 0) found = res;
    }
    ok(name, found !== null, 'перенос не наблюдался');
    const byId = new Map();
    let capSum = 0;
    for (const d of found.deposits) {
      byId.set(d.id, d);
      capSum += d.maxStockG;
    }
    for (const ev of found.relocationEvents) {
      const d = byId.get(ev.id);
      ok(name, d && ev.oldCell !== ev.newCell, 'перенос на ту же клетку');
      ok(name, ev.day >= 1 && ev.day <= MODEL.horizonDays, 'неверный день переноса');
      ok(name, ev.stockG >= 0 && ev.stockG <= d.maxStockG + 1e-6, 'запас переноса вне предела');
      ok(name, geom.tiles[ev.newCell] === 1 && geom.reachable[ev.newCell] === 1, 'перенос не на сушу');
    }
    const activeCells = new Set();
    for (const d of found.deposits) {
      if (d.active) {
        ok(name, !activeCells.has(d.cell), 'две активные залежи на одной клетке');
        activeCells.add(d.cell);
        ok(name, geom.tiles[d.cell] === 1 && geom.reachable[d.cell] === 1, 'активная залежь вне суши');
      } else {
        ok(name, d.pending, 'неактивная залежь не в ожидании');
      }
    }
    ok(name, activeCells.size <= found.deposits.length, 'дублирование клеток');
    ok(name, Math.abs(capSum - found.metrics.initialStockG) <= 1e-4, 'перенос создал лишний запас');
    for (const v of found.timeline) {
      ok(name, v <= found.metrics.initialStockG + 1e-4, 'перенос превысил общий запас');
    }
    passed.push(name);
  }

  {
    const name = 'ограничение груза 4800 г на поход';
    let rich = null;
    for (let h = 0; h < 40 && !rich; h++) {
      const base = makeBaseHistory(geom, 1357, h);
      for (const d of base.deposits) {
        if (d.maxStockG > MODEL.cargoLimitG) {
          rich = d;
          break;
        }
      }
    }
    ok(name, rich !== null, 'не найдена залежь тяжелее 4800 г');
    const single = { deposits: [Object.assign({}, rich)] };
    const res = simulateHistory(geom, single, {
      density: 0.5, regen: 0, rivals: 0, strategy: 'switch', relocation: 'inplace'
    }, 1357, 0, { detailed: true });
    const capUnits = Math.floor(MODEL.cargoLimitG / rich.unitG + 1e-9);
    const expected = capUnits * rich.unitG;
    ok(name, res.metrics.maxTripGrams > 0, 'поход не дал добычи');
    ok(name, res.metrics.maxTripGrams <= MODEL.cargoLimitG + 1e-6, 'превышен груз 4800 г');
    ok(name, res.metrics.maxTripGrams === expected, 'груз не ограничил богатую залежь');
    ok(name, expected < rich.maxStockG, 'предел груза не сработал');
    const base = makeBaseHistory(geom, 1357, 0);
    const res2 = simulateHistory(geom, base, {
      density: 2, regen: 0, rivals: 2, strategy: 'switch', relocation: 'inplace'
    }, 1357, 0, { detailed: true });
    ok(name, res2.metrics.maxTripGrams <= MODEL.cargoLimitG + 1e-6, 'превышен груз в плотном прогоне');
    passed.push(name);
  }

  {
    const name = 'воспроизводимость зерна и чувствительность к смене зерна';
    ok(name, quickA !== null, 'нет быстрого прогона');
    const b = run(map, 'quick', 4242);
    const c = run(map, 'quick', 4243);
    ok(name, JSON.stringify(quickA) === JSON.stringify(b), 'повтор того же зерна отличается');
    ok(name, JSON.stringify(quickA.rows) !== JSON.stringify(c.rows), 'смена зерна не изменила расчёт');
    ok(name, c.histories === quickA.histories && c.rows.length === quickA.rows.length, 'сменилась структура серии');
    passed.push(name);
  }

  {
    const name = 'сводка, диаграмма и размер ответа в пределах лимита';
    ok(name, quickA !== null, 'нет быстрого прогона');
    const total = quickA.summary.length + quickA.chart.length;
    ok(name, total > 0 && total <= 5000, 'сводка и диаграмма длиннее 5000 знаков');
    ok(name, !/[<>]/.test(quickA.summary + quickA.chart), 'в тексте есть HTML-символы');
    ok(name, !/[\r\n]/.test(quickA.chart), 'диаграмма не в одну строку');
    ok(name, /г\/ч/.test(quickA.chart) && /Легенда/.test(quickA.chart), 'нет единиц или легенды');
    ok(name, quickA.summary.indexOf('гипотез') >= 0, 'не оговорена гипотеза ускоренного темпа');
    const bytes = JSON.stringify(quickA).length;
    ok(name, bytes <= 8 * 1024 * 1024, 'ответ больше 8 МБ');
    passed.push(name);
  }

  return passed;
}
