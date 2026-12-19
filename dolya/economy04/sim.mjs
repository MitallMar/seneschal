// Расчёт экономики отрядов искателей: месячный шаг, отдельные балансы отрядов.
// Чистая модель без внешних обращений. Все суммы в медяках, аналитические дроби не округляются.

const LOT = 2000;
const FAM = 5;
const STORE_CAP_LOTS = 20;
const STORE_RENT_PER_LOT = 100;
const EXPORT_CAP_LOTS = 20;
const EXPORT_TRANSPORT_PER_LOT = 200;
const PRODUCT_PRICE = 6000;
const PRODUCT_RECIPE_VALUE = 4000;
const PRODUCT_PAIRS = [[0, 1], [2, 3]];
const PRODUCT_PER_TYPE_CAP = 2;
const PRODUCT_TOTAL_CAP = 4;
const CARE_COST = 20;
const INJURY_RATE = 0.004;
const SEVERE_RATE = 0.0008;
const BRIBE_RATE = 0.02;
const BRIBE_COST = 10;
const AID_DEATH = 200;
const AID_MAIM = 100;
const AID_SHARE = 0.10;
const LOAN_AMOUNT = 200;
const LOAN_MONTHS = 10;
const LOAN_PRINCIPAL = 20;
const LOAN_MONTH_RATE = 0.01;

function finiteNum(v, d) {
  return typeof v === 'number' && Number.isFinite(v) ? v : d;
}

function mix32(x) {
  let h = x >>> 0;
  h = Math.imul(h ^ (h >>> 16), 0x85ebca6b) >>> 0;
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35) >>> 0;
  return (h ^ (h >>> 16)) >>> 0;
}

function hashText(text) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

function draw(seed, purpose, month, idx) {
  let h = hashText(String(purpose));
  h = mix32(h ^ (seed >>> 0));
  h = mix32(h ^ Math.imul((month | 0) + 1, 0x9e3779b1));
  h = mix32(h ^ Math.imul((idx | 0) + 1, 0x85ebca77));
  return h / 4294967296;
}

function pickWeighted(x, weights, total) {
  const n = weights.length;
  if (!(total > 0) || n === 0) return 0;
  const target = x * total;
  let acc = 0;
  for (let i = 0; i < n; i++) {
    const w = weights[i] > 0 ? weights[i] : 0;
    acc += w;
    if (target <= acc) return i;
  }
  return n - 1;
}

function makeWeights(weights) {
  const out = [];
  if (Array.isArray(weights)) {
    for (let i = 0; i < weights.length; i++) out.push(finiteNum(weights[i], 0));
  }
  if (out.length === 0) out.push(1);
  return out;
}

export function run(o, p) {
  const opt = o && typeof o === 'object' ? o : {};
  const plan = p && typeof p === 'object' ? p : {};
  const cfg = {
    seed: finiteNum(opt.seed, 1847),
    tag: typeof opt.tag === 'string' ? opt.tag : '',
    months: Math.max(0, Math.floor(finiteNum(opt.months, 120))),
    k: finiteNum(opt.k, 20),
    sub: finiteNum(opt.sub, 0.35),
    store: finiteNum(opt.store, 3),
    shop: finiteNum(opt.shop, 1),
    mix: finiteNum(opt.mix, 1),
    exportRate: finiteNum(opt.exportRate, 0.6),
    lag: Math.max(0, Math.floor(finiteNum(opt.lag, 2))),
    discount: finiteNum(opt.discount, 0.7),
    reserve: finiteNum(opt.reserve, 6),
    review: Math.max(1, Math.floor(finiteNum(opt.review, 3))),
    budget: Math.max(0, finiteNum(opt.budget, 80000)),
    exit: finiteNum(opt.exit, 1),
    adaptive: finiteNum(opt.adaptive, 1),
    aid: finiteNum(opt.aid, 1),
    injury: finiteNum(opt.injury, 1),
    bribe: finiteNum(opt.bribe, 0),
    loan: finiteNum(opt.loan, 0),
    scale: finiteNum(opt.scale, 1),
    split: finiteNum(opt.split, 0)
  };
  const splitOne = cfg.split === 1;
  const months = cfg.months;
  const seed = cfg.seed;

  const roster = Array.isArray(plan.roster) ? plan.roster.slice() : [];
  const teamsN = roster.length;
  const accounts = plan.accounts && typeof plan.accounts === 'object' ? plan.accounts : {};
  const world = plan.world && typeof plan.world === 'object' ? plan.world : {};
  const weights = makeWeights(world.weights);
  const k = weights.length;
  const weightTotal = weights.reduce((s, x) => s + (x > 0 ? x : 0), 0);

  const rawSites = Array.isArray(world.sites) ? world.sites : [];
  const sites = rawSites.map((rawSite, index) => {
    const cap = Math.max(0, finiteNum(rawSite && rawSite.cap, 0));
    return {
      idx: index,
      id: rawSite && rawSite.id !== undefined ? rawSite.id : index,
      f: Math.max(0, Math.floor(finiteNum(rawSite && rawSite.f, 0))),
      good: Math.max(0, Math.floor(finiteNum(rawSite && rawSite.good, 0))),
      growth: Math.max(0, finiteNum(rawSite && rawSite.growth, 0)),
      cap,
      stock: cap,
      growthAdded: 0,
      harvestedTotal: 0
    };
  });
  const sitesByGood = Array.from({ length: k }, () => []);
  const goodFamily = new Array(k).fill(0);
  const goodsWithSites = [];
  for (let i = 0; i < sites.length; i++) {
    const site = sites[i];
    if (site.good >= 0 && site.good < k) {
      sitesByGood[site.good].push(site.idx);
      goodFamily[site.good] = site.f;
    }
  }
  for (let g = 0; g < k; g++) {
    if (sitesByGood[g].length > 0) goodsWithSites.push(g);
    else {
      const step = Math.max(1, Math.floor(k / FAM));
      goodFamily[g] = Math.min(FAM - 1, Math.floor(g / step));
    }
  }

  const teams = [];
  let startTotal = 0;
  let borrowedTotal = 0;
  for (let t = 0; t < teamsN; t++) {
    const type = roster[t];
    const acc = accounts[type] || accounts.regular || accounts.young || accounts.deep || {
      n: 1,
      heads: 1,
      shares: 2,
      fee: 0.3,
      rate: 1,
      personalCosts: [],
      idle: [],
      expedition: 0,
      deposit: 0,
      monthLoad: 0
    };
    const personalCosts = Array.isArray(acc.personalCosts) ? acc.personalCosts : [];
    const idleCosts = Array.isArray(acc.idle) ? acc.idle : [];
    const n = Math.max(0, Math.floor(finiteNum(acc.n, personalCosts.length)));
    const members = [];
    let personalStart = 0;
    for (let j = 0; j < n; j++) {
      const pc = personalCosts[j] || personalCosts[0] || {};
      const idle = idleCosts[j] || idleCosts[0] || {};
      const startCash = cfg.reserve * finiteNum(idle.initialHard, finiteNum(idle.hard, 0));
      personalStart += startCash;
      members.push({
        slot: j,
        cash: startCash,
        pc,
        idle
      });
    }
    const deposit = finiteNum(acc.deposit, 0);
    const expedition = finiteNum(acc.expedition, 0);
    const baseStart = personalStart + deposit + expedition;
    let pot = deposit + expedition;
    let borrowed = 0;
    let debt = 0;
    if (cfg.loan === 1) {
      pot += LOAN_AMOUNT;
      debt = LOAN_AMOUNT;
      borrowed = LOAN_AMOUNT;
      borrowedTotal += LOAN_AMOUNT;
    }
    startTotal += baseStart;
    const common = personalStart + pot;
    let fixedGood = 0;
    let fixedSite = -1;
    if (cfg.adaptive === 0) {
      const q = teamsN > 0 ? (((t + 0.5) / teamsN) % 1) : 0;
      fixedGood = pickWeighted(q, weights, weightTotal);
      const glist = sitesByGood[fixedGood] || [];
      if (glist.length > 0) {
        const idx = Math.floor(draw(seed, 'fixsite', 0, t) * glist.length) % glist.length;
        fixedSite = glist[idx];
      } else if (sites.length > 0) {
        fixedSite = Math.floor(draw(seed, 'fixsite', 0, t) * sites.length) % sites.length;
        fixedGood = sites[fixedSite].good;
      }
    }
    const prefs = new Array(k).fill(0);
    if (cfg.adaptive === 1) {
      for (let g = 0; g < k; g++) {
        prefs[g] = (draw(seed, 'pref', 0, t * 100000 + g) - 0.5) * 0.4;
      }
    }
    const siteScore = new Array(sites.length).fill(0);
    const flowHistory = [];
    teams.push({
      idx: t,
      type,
      acc,
      n,
      members,
      pot,
      common,
      debt,
      borrowed,
      startCash: baseStart,
      gearFund: 0,
      pause: 0,
      pauseAtStart: false,
      alive: true,
      exitMonth: 0,
      exitReason: '',
      fixedGood,
      fixedSite,
      prefs,
      siteScore,
      chosenGood: -1,
      chosenSite: -1,
      claimLots: 0,
      desiredLots: 0,
      allocLots: 0,
      active: false,
      rawCashMonth: 0,
      inputCashMonth: 0,
      exportCashMonth: 0,
      rentMonth: 0,
      cumRaw: 0,
      cumInput: 0,
      cumExport: 0,
      cumFees: 0,
      cumTravel: 0,
      cumHard: 0,
      cumLeisure: 0,
      cumGear: 0,
      cumRemit: 0,
      cumRent: 0,
      cumCare: 0,
      cumAid: 0,
      cumBribes: 0,
      cumInterest: 0,
      cumPrincipal: 0,
      flowHistory,
      lastSnap: null
    });
  }

  const total = {
    harvested: 0,
    raw: 0,
    inputs: 0,
    exported: 0,
    wasted: 0,
    surplus: 0,
    agedSold: 0,
    rawCash: 0,
    inputCash: 0,
    exportCash: 0,
    finalCash: 0,
    fees: 0,
    travel: 0,
    hard: 0,
    leisure: 0,
    gear: 0,
    remit: 0,
    cut: 0,
    rent: 0,
    care: 0,
    aidCash: 0,
    bribes: 0,
    interest: 0,
    principal: 0,
    borrowed: borrowedTotal,
    start: startTotal,
    end: 0,
    teamMonths: 0,
    activeMonths: 0,
    broke: 0,
    changed: 0,
    personalExit: 0,
    inventory: 0,
    profitable: 0,
    stockError: 0,
    cashError: 0
  };

  const famStats = {
    harvested: new Array(FAM).fill(0),
    raw: new Array(FAM).fill(0),
    inputs: new Array(FAM).fill(0),
    exported: new Array(FAM).fill(0),
    wasted: new Array(FAM).fill(0)
  };
  let batches = [];
  const surplusHistory = Array.from({ length: FAM }, () => new Array(months + 1).fill(0));
  let lastSalesRatio = new Array(FAM).fill(0.5);
  const monthly = [];
  const storyNeeded = cfg.seed === 1847 && cfg.tag === 'grid' && teamsN === 50 &&
    Math.abs(cfg.budget - 80000) < 1e-9 && Math.abs(cfg.exportRate - 0.6) < 1e-9;
  let storyTarget = -1;
  if (storyNeeded) {
    for (let i = 0; i < teamsN; i++) {
      if (roster[i] === 'regular') {
        storyTarget = i;
        break;
      }
    }
    if (storyTarget < 0 && teamsN > 0) storyTarget = 0;
  }
  const storySnaps = [];

  const ma = {
    rawCash: 0,
    inputCash: 0,
    exportCash: 0,
    finalCash: 0,
    exported: 0,
    surplus: 0,
    travel: 0,
    hard: 0,
    fees: 0,
    broke: 0,
    changed: 0,
    famRaw: new Array(FAM).fill(0),
    famInputs: new Array(FAM).fill(0),
    famExported: new Array(FAM).fill(0),
    famHarvest: new Array(FAM).fill(0)
  };

  function addWasted(batch, amount) {
    if (!(amount > 0)) return;
    total.wasted += amount;
    const f = batch.family;
    if (f >= 0 && f < FAM) famStats.wasted[f] += amount;
    batch.qty -= amount;
    if (batch.qty < 1e-9) batch.qty = 0;
  }

  function consumeDirect(target, fam, flexible, amount) {
    let left = amount;
    let consumed = 0;
    for (let i = 0; i < batches.length && left > 1e-12; i++) {
      const b = batches[i];
      if (b.qty <= 1e-12) continue;
      const match = flexible ? (b.family === fam) : (b.good === target);
      if (!match) continue;
      const take = Math.min(b.qty, left);
      if (!(take > 0)) continue;
      b.qty -= take;
      if (b.qty < 1e-9) b.qty = 0;
      left -= take;
      consumed += take;
      const owner = teams[b.owner];
      if (owner) owner.rawCashMonth += take;
      total.rawCash += take;
      ma.rawCash += take;
      total.raw += take;
      if (b.family >= 0 && b.family < FAM) {
        famStats.raw[b.family] += take;
        ma.famRaw[b.family] += take;
      }
      if (b.age > 0) total.agedSold += take;
    }
    return consumed;
  }

  function consumeFamily(fam, amount, kind) {
    let left = amount;
    let consumed = 0;
    for (let i = 0; i < batches.length && left > 1e-12; i++) {
      const b = batches[i];
      if (b.qty <= 1e-12 || b.family !== fam) continue;
      const take = Math.min(b.qty, left);
      if (!(take > 0)) continue;
      b.qty -= take;
      if (b.qty < 1e-9) b.qty = 0;
      left -= take;
      consumed += take;
      const owner = teams[b.owner];
      if (kind === 'input') {
        if (owner) owner.inputCashMonth += take;
        total.inputs += take;
        total.inputCash += take;
        ma.inputCash += take;
        if (fam >= 0 && fam < FAM) {
          famStats.inputs[fam] += take;
          ma.famInputs[fam] += take;
        }
      } else if (kind === 'export') {
        const cash = take * cfg.discount;
        if (owner) owner.exportCashMonth += cash;
        total.exportCash += cash;
        ma.exportCash += cash;
        total.exported += take;
        ma.exported += take;
        if (fam >= 0 && fam < FAM) {
          famStats.exported[fam] += take;
          ma.famExported[fam] += take;
        }
      }
      if (b.age > 0) total.agedSold += take;
    }
    return consumed;
  }

  function familyTotal(fam) {
    let s = 0;
    for (let i = 0; i < batches.length; i++) {
      const b = batches[i];
      if (b.qty > 1e-12 && b.family === fam) s += b.qty;
    }
    return s;
  }

  function teamFreeCash(team) {
    if (splitOne) return team.common;
    let s = team.pot;
    for (let i = 0; i < team.members.length; i++) s += team.members[i].cash;
    return s;
  }

  function mandatoryMonthly(team) {
    const acc = team.acc;
    const rate = finiteNum(acc.rate, 1);
    const pcs = Array.isArray(acc.personalCosts) ? acc.personalCosts : [];
    let hard = 0;
    for (let i = 0; i < pcs.length; i++) hard += finiteNum(pcs[i] && pcs[i].hard, 0) * rate;
    return hard + finiteNum(acc.expedition, 0) * rate;
  }

  const targetStoryActive = storyNeeded && storyTarget >= 0;

  for (let month = 1; month <= months; month++) {
    ma.rawCash = 0;
    ma.inputCash = 0;
    ma.exportCash = 0;
    ma.finalCash = 0;
    ma.exported = 0;
    ma.surplus = 0;
    ma.travel = 0;
    ma.hard = 0;
    ma.fees = 0;
    ma.broke = 0;
    ma.changed = 0;
    ma.famRaw.fill(0);
    ma.famInputs.fill(0);
    ma.famExported.fill(0);
    ma.famHarvest.fill(0);

    const aliveAtStart = [];
    for (let i = 0; i < teams.length; i++) {
      if (teams[i].alive) aliveAtStart.push(teams[i]);
    }
    total.teamMonths += aliveAtStart.length;

    for (let s = 0; s < sites.length; s++) {
      const site = sites[s];
      if (site.stock < site.cap && site.growth > 0) {
        const room = site.cap - site.stock;
        const add = Math.min(site.growth, room);
        if (add > 0) {
          site.stock += add;
          site.growthAdded += add;
        }
      }
    }

    const siteDesired = new Array(sites.length).fill(0);
    const siteChoosers = Array.from({ length: sites.length }, () => []);
    const activeTeams = [];
    for (let ai = 0; ai < aliveAtStart.length; ai++) {
      const team = aliveAtStart[ai];
      const acc = team.acc;
      team.pauseAtStart = team.pause > 0;
      let active = true;
      if (team.pauseAtStart) {
        active = false;
      } else {
        const rate = finiteNum(acc.rate, 1);
        const travelRate = finiteNum(acc.expedition, 0) * rate;
        const need = finiteNum(acc.deposit, 0) + travelRate;
        const avail = splitOne ? team.common : team.pot;
        if (!(avail >= need - 1e-9)) active = false;
      }
      team.active = active;
      team.chosenGood = -1;
      team.chosenSite = -1;
      team.claimLots = finiteNum(acc.monthLoad, 0) / LOT * cfg.scale;
      team.desiredLots = 0;
      team.allocLots = 0;
      if (!active) continue;
      total.activeMonths += 1;
      activeTeams.push(team);
      let chosenGood = -1;
      let chosenSite = -1;
      if (cfg.adaptive === 0) {
        chosenGood = team.fixedGood;
        chosenSite = team.fixedSite;
      } else {
        if (goodsWithSites.length > 0) {
          let bestScore = -Infinity;
          for (let gi = 0; gi < goodsWithSites.length; gi++) {
            const g = goodsWithSites[gi];
            const sc = team.prefs[g] + 0.05 * draw(seed, 'explore', month, team.idx * 100000 + g);
            if (sc > bestScore) {
              bestScore = sc;
              chosenGood = g;
            }
          }
        } else if (k > 0) {
          chosenGood = Math.min(k - 1, Math.floor(draw(seed, 'explore', month, team.idx) * k));
        }
        const glist = chosenGood >= 0 ? sitesByGood[chosenGood] : [];
        if (glist.length > 0) {
          let bestSiteScore = -Infinity;
          for (let si = 0; si < glist.length; si++) {
            const scIdx = glist[si];
            const sc = team.siteScore[scIdx] + 0.05 * draw(seed, 'site', month, team.idx * 100000 + scIdx);
            if (sc > bestSiteScore) {
              bestSiteScore = sc;
              chosenSite = scIdx;
            }
          }
        }
      }
      team.chosenGood = chosenGood;
      team.chosenSite = chosenSite;
      if (chosenSite >= 0 && chosenSite < sites.length) {
        const r = draw(seed, 'harvest', month, team.idx);
        let success;
        if (r < 0.06) success = 0;
        else if (r < 0.16) success = 0.5;
        else success = 0.9 + 0.4 * ((r - 0.16) / 0.84);
        const desired = team.claimLots * success;
        team.desiredLots = desired;
        if (desired > 0) {
          siteDesired[chosenSite] += desired;
          siteChoosers[chosenSite].push(team);
        }
      }
    }

    for (let s = 0; s < sites.length; s++) {
      const totalDesired = siteDesired[s];
      if (!(totalDesired > 0)) continue;
      const site = sites[s];
      const avail = site.stock > 0 ? site.stock : 0;
      const factor = totalDesired <= avail ? 1 : (avail / totalDesired);
      const list = siteChoosers[s];
      for (let qi = 0; qi < list.length; qi++) {
        const team = list[qi];
        const alloc = team.desiredLots * factor;
        if (alloc > 0) {
          team.allocLots = alloc;
          site.stock -= alloc;
          if (site.stock < 1e-9) site.stock = 0;
          site.harvestedTotal += alloc;
          const qty = alloc * LOT;
          total.harvested += qty;
          const fam = site.f;
          if (fam >= 0 && fam < FAM) {
            famStats.harvested[fam] += qty;
            ma.famHarvest[fam] += qty;
          }
          batches.push({
            owner: team.idx,
            family: fam,
            good: site.good,
            qty,
            age: 0,
            born: month
          });
        }
      }
    }

    // Местные покупки города: прямое сырьё.
    const cityBudget = cfg.budget > 0 ? cfg.budget : 0;
    let rawBudget = 0;
    let prodBudget = 0;
    if (cfg.shop === 0) {
      rawBudget = cityBudget;
    } else if (cfg.shop === 1) {
      rawBudget = cityBudget * 0.7;
      prodBudget = cityBudget * 0.3;
    } else if (cfg.shop === 2) {
      rawBudget = cityBudget;
      prodBudget = cityBudget * 0.3;
    } else {
      rawBudget = cityBudget;
    }
    if (rawBudget > 1e-9) {
      const ordersN = rawBudget / LOT;
      const nOrdInt = Math.max(1, Math.ceil(ordersN - 1e-9));
      const nLoop = Math.ceil(ordersN - 1e-9);
      for (let j = 0; j < nLoop; j++) {
        const orderAmount = Math.min(LOT, rawBudget - j * LOT);
        if (!(orderAmount > 1e-9)) break;
        const targetGood = pickWeighted(draw(seed, 'order', month, j), weights, weightTotal);
        const fam = targetGood >= 0 && targetGood < k ? goodFamily[targetGood] : 0;
        let flexible;
        if (cfg.mix === 1) {
          if (cfg.sub >= 1) flexible = true;
          else if (cfg.sub <= 0) flexible = false;
          else {
            const slot = (((j + (month % nOrdInt)) % nOrdInt) + 0.5) / nOrdInt;
            flexible = slot < cfg.sub;
          }
        } else {
          flexible = draw(seed, 'flex', month, j) < cfg.sub;
        }
        consumeDirect(targetGood, fam, flexible, orderAmount);
      }
    }

    // Изделия мастерских: два вида из разных пар семейств.
    if (prodBudget > 1e-9) {
      let budgetLeft = prodBudget;
      let made = 0;
      const perType = [0, 0];
      while (made < PRODUCT_TOTAL_CAP) {
        let madeOne = false;
        const order = made % 2 === 0 ? [0, 1] : [1, 0];
        for (let oi = 0; oi < order.length; oi++) {
          const typeIdx = order[oi];
          if (perType[typeIdx] >= PRODUCT_PER_TYPE_CAP) continue;
          if (budgetLeft < PRODUCT_PRICE - 1e-9) continue;
          const pair = PRODUCT_PAIRS[typeIdx];
          if (familyTotal(pair[0]) < LOT - 1e-9) continue;
          if (familyTotal(pair[1]) < LOT - 1e-9) continue;
          consumeFamily(pair[0], LOT, 'input');
          consumeFamily(pair[1], LOT, 'input');
          budgetLeft -= PRODUCT_PRICE;
          total.finalCash += PRODUCT_PRICE;
          ma.finalCash += PRODUCT_PRICE;
          perType[typeIdx] += 1;
          made += 1;
          madeOne = true;
          break;
        }
        if (!madeOne) break;
      }
    }

    if (batches.length > 0) {
      batches = batches.filter((b) => b.qty > 1e-9);
    }

    // Предложение внешним купцам после местных покупок.
    const offered = new Array(FAM).fill(0);
    for (let i = 0; i < batches.length; i++) {
      const b = batches[i];
      if (b.qty > 1e-9 && b.family >= 0 && b.family < FAM) offered[b.family] += b.qty;
    }
    let offeredTotal = 0;
    for (let f = 0; f < FAM; f++) {
      offeredTotal += offered[f];
      surplusHistory[f][month] = offered[f];
    }
    ma.surplus = offeredTotal;
    total.surplus += offeredTotal;

    const exportMargin = LOT * cfg.discount - EXPORT_TRANSPORT_PER_LOT;
    if (cfg.exportRate > 0 && exportMargin > 0 && month > cfg.lag) {
      const prevMonth = month - cfg.lag;
      if (prevMonth >= 1) {
        const eligible = new Array(FAM).fill(0);
        let totalEligible = 0;
        for (let f = 0; f < FAM; f++) {
          const capF = cfg.exportRate * surplusHistory[f][prevMonth];
          let e = Math.min(offered[f], capF);
          if (!(e > 0)) e = 0;
          eligible[f] = e;
          totalEligible += e;
        }
        const capValue = EXPORT_CAP_LOTS * LOT;
        const factor = totalEligible > capValue ? capValue / totalEligible : 1;
        for (let f = 0; f < FAM; f++) {
          const amount = eligible[f] * factor;
          if (amount > 1e-12 && familyTotal(f) > 0) {
            consumeFamily(f, amount, 'export');
          }
        }
      }
    }

    if (batches.length > 0) {
      batches = batches.filter((b) => b.qty > 1e-9);
    }

    // Наблюдавшийся сбыт по семействам для выбора промысла.
    const currentSalesRatio = new Array(FAM).fill(0.5);
    for (let f = 0; f < FAM; f++) {
      const sold = ma.famRaw[f] + ma.famInputs[f] + ma.famExported[f];
      const denom = sold + offered[f];
      currentSalesRatio[f] = denom > 1e-9 ? Math.max(0, Math.min(1, sold / denom)) : 0.5;
    }

    // Склад: срок хранения, вместимость, аренда, списание.
    if (batches.length > 0) {
      if (cfg.store <= 0) {
        for (let i = 0; i < batches.length; i++) {
          const b = batches[i];
          if (b.qty > 1e-9) addWasted(b, b.qty);
        }
        batches = [];
      } else {
        const kept = [];
        for (let i = 0; i < batches.length; i++) {
          const b = batches[i];
          if (b.qty <= 1e-9) continue;
          b.age += 1;
          if (b.age > cfg.store) {
            addWasted(b, b.qty);
          } else {
            kept.push(b);
          }
        }
        const capValue = STORE_CAP_LOTS * LOT;
        let used = 0;
        const finalBatches = [];
        for (let i = 0; i < kept.length; i++) {
          const b = kept[i];
          if (b.qty <= 1e-9) continue;
          const room = capValue - used;
          if (room <= 1e-9) {
            addWasted(b, b.qty);
            continue;
          }
          if (b.qty > room + 1e-9) {
            const discard = b.qty - room;
            addWasted(b, discard);
          }
          if (b.qty > 1e-9) {
            finalBatches.push(b);
            used += b.qty;
            const rent = (b.qty / LOT) * STORE_RENT_PER_LOT;
            const owner = teams[b.owner];
            if (owner) owner.rentMonth += rent;
            total.rent += rent;
          }
        }
        batches = finalBatches;
      }
    }

    // Финансы отрядов за месяц.
    for (let ti = 0; ti < aliveAtStart.length; ti++) {
      const team = aliveAtStart[ti];
      const acc = team.acc;
      const revenueRaw = team.rawCashMonth;
      const revenueInput = team.inputCashMonth;
      const revenueExport = team.exportCashMonth;
      team.rawCashMonth = 0;
      team.inputCashMonth = 0;
      team.exportCashMonth = 0;
      const revenue = revenueRaw + revenueInput + revenueExport;
      const rent = team.rentMonth;
      team.rentMonth = 0;
      const active = team.active;
      const rate = finiteNum(acc.rate, 1);
      const travel = active ? finiteNum(acc.expedition, 0) * rate : 0;
      const fee = finiteNum(acc.fee, 0.3) * revenue;
      ma.travel += travel;
      total.travel += travel;
      ma.fees += fee;
      total.fees += fee;

      let injuries = 0;
      let deaths = 0;
      let maims = 0;
      let bribeCost = 0;
      if (active) {
        for (let j = 0; j < team.n; j++) {
          const pid = team.idx * 16 + j;
          if (cfg.injury > 0) {
            const sevP = SEVERE_RATE * cfg.injury;
            const injP = INJURY_RATE * cfg.injury;
            const sevRoll = draw(seed, 'sev', month, pid);
            if (sevRoll < sevP) {
              injuries += 1;
              const isDeath = draw(seed, 'sevtype', month, pid) < 0.5;
              if (isDeath) deaths += 1;
              else maims += 1;
              if (team.pause < 2) team.pause = 2;
            } else {
              const injRoll = draw(seed, 'inj', month, pid);
              if (injRoll < injP) {
                injuries += 1;
                if (team.pause < 1) team.pause = 1;
              }
            }
          }
        }
        if (cfg.bribe === 1) {
          if (draw(seed, 'bribe', month, team.idx) < BRIBE_RATE) {
            bribeCost = BRIBE_COST;
            total.bribes += BRIBE_COST;
          }
        }
      }
      const care = injuries * CARE_COST;
      total.care += care;
      const eventAid = cfg.aid === 1 ? (deaths * AID_DEATH + maims * AID_MAIM) : 0;

      const plans = [];
      for (let j = 0; j < team.n; j++) {
        const member = team.members[j];
        const pc = member.pc || {};
        const idle = member.idle || {};
        if (active) {
          plans.push({
            hard: finiteNum(pc.hard, 0) * rate,
            leisure: finiteNum(pc.leisure, 0) * rate,
            gear: finiteNum(pc.kit, 0) * rate,
            remit: finiteNum(pc.remit, 0) * rate
          });
        } else {
          plans.push({
            hard: finiteNum(idle.hard, 0),
            leisure: finiteNum(idle.leisure, 0),
            gear: finiteNum(idle.kit, 0),
            remit: finiteNum(idle.remit, 0)
          });
        }
      }

      let interestPaid = 0;
      let principalPaid = 0;
      let aid2 = 0;
      let monthHard = 0;
      let monthLeisure = 0;
      let monthGear = 0;
      let monthRemit = 0;
      let monthCut = 0;
      let personalShort = false;
      let teamShort = false;
      let shareAmount = 0;

      if (!splitOne) {
        const pot0 = team.pot;
        let available = pot0 + revenue - fee - travel - rent - care - bribeCost - eventAid;
        if (cfg.loan === 1 && month <= LOAN_MONTHS && team.debt > 1e-9) {
          const interestDue = LOAN_MONTH_RATE * team.debt;
          const principalDue = Math.min(LOAN_PRINCIPAL, team.debt);
          const due = interestDue + principalDue;
          const availDebt = Math.max(0, available);
          const pay = Math.min(due, availDebt);
          interestPaid = Math.min(pay, interestDue);
          principalPaid = Math.min(pay - interestPaid, principalDue);
          if (principalPaid < 0) principalPaid = 0;
          team.debt = Math.max(0, team.debt - principalPaid);
          available -= (interestPaid + principalPaid);
          total.interest += interestPaid;
          total.principal += principalPaid;
        }
        let residual = available - pot0;
        if (cfg.aid === 2 && residual > 0) {
          aid2 = residual * AID_SHARE;
          residual -= aid2;
        }
        if (residual > 0) {
          shareAmount = residual / (team.n + 1);
          for (let j = 0; j < team.members.length; j++) {
            team.members[j].cash += shareAmount;
          }
          team.pot = pot0 + shareAmount;
        } else {
          team.pot = pot0 + residual;
        }
        for (let j = 0; j < team.members.length; j++) {
          const member = team.members[j];
          const pl = plans[j];
          member.cash -= pl.hard;
          monthHard += pl.hard;
          if (member.cash < -1e-9) personalShort = true;
          let availOpt = member.cash > 0 ? member.cash : 0;
          const aRemit = Math.min(availOpt, pl.remit);
          availOpt -= aRemit;
          const aGear = Math.min(availOpt, pl.gear);
          availOpt -= aGear;
          const aLeisure = Math.min(availOpt, pl.leisure);
          member.cash -= (aRemit + aGear + aLeisure);
          team.gearFund += aGear;
          monthLeisure += aLeisure;
          monthGear += aGear;
          monthRemit += aRemit;
          monthCut += (pl.leisure - aLeisure) + (pl.gear - aGear) + (pl.remit - aRemit);
        }
        if (team.pot < -1e-7) teamShort = true;
      } else {
        const common0 = team.common;
        let available = common0 + revenue - fee - travel - rent - care - bribeCost - eventAid;
        if (cfg.loan === 1 && month <= LOAN_MONTHS && team.debt > 1e-9) {
          const interestDue = LOAN_MONTH_RATE * team.debt;
          const principalDue = Math.min(LOAN_PRINCIPAL, team.debt);
          const due = interestDue + principalDue;
          const availDebt = Math.max(0, available);
          const pay = Math.min(due, availDebt);
          interestPaid = Math.min(pay, interestDue);
          principalPaid = Math.min(pay - interestPaid, principalDue);
          if (principalPaid < 0) principalPaid = 0;
          team.debt = Math.max(0, team.debt - principalPaid);
          available -= (interestPaid + principalPaid);
          total.interest += interestPaid;
          total.principal += principalPaid;
        }
        let residual = available - common0;
        if (cfg.aid === 2 && residual > 0) {
          aid2 = residual * AID_SHARE;
          residual -= aid2;
        }
        team.common = common0 + residual;
        let totalHard = 0;
        let totalLeisurePlan = 0;
        let totalGearPlan = 0;
        let totalRemitPlan = 0;
        for (let j = 0; j < plans.length; j++) {
          totalHard += plans[j].hard;
          totalLeisurePlan += plans[j].leisure;
          totalGearPlan += plans[j].gear;
          totalRemitPlan += plans[j].remit;
        }
        team.common -= totalHard;
        monthHard = totalHard;
        if (team.common < -1e-9) teamShort = true;
        let availOpt = team.common > 0 ? team.common : 0;
        const aRemit = Math.min(availOpt, totalRemitPlan);
        availOpt -= aRemit;
        const aGear = Math.min(availOpt, totalGearPlan);
        availOpt -= aGear;
        const aLeisure = Math.min(availOpt, totalLeisurePlan);
        team.common -= (aRemit + aGear + aLeisure);
        team.gearFund += aGear;
        monthLeisure = aLeisure;
        monthGear = aGear;
        monthRemit = aRemit;
        monthCut = (totalLeisurePlan - aLeisure) + (totalGearPlan - aGear) + (totalRemitPlan - aRemit);
      }

      const teamAid = eventAid + aid2;
      total.aidCash += teamAid;
      ma.hard += monthHard;
      total.hard += monthHard;
      total.leisure += monthLeisure;
      total.gear += monthGear;
      total.remit += monthRemit;
      total.cut += monthCut;

      team.cumRaw += revenueRaw;
      team.cumInput += revenueInput;
      team.cumExport += revenueExport;
      team.cumFees += fee;
      team.cumTravel += travel;
      team.cumHard += monthHard;
      team.cumLeisure += monthLeisure;
      team.cumGear += monthGear;
      team.cumRemit += monthRemit;
      team.cumRent += rent;
      team.cumCare += care;
      team.cumAid += teamAid;
      team.cumBribes += bribeCost;
      team.cumInterest += interestPaid;
      team.cumPrincipal += principalPaid;

      const flow = revenue - fee - travel - rent - care - teamAid - bribeCost -
        interestPaid - monthHard - monthLeisure - monthRemit;
      team.flowHistory.push(flow);

      if (cfg.exit === 1) {
        if (!splitOne) {
          if (personalShort || teamShort) {
            team.alive = false;
            team.exitMonth = month;
            team.exitReason = 'broke';
            total.broke += 1;
            ma.broke += 1;
            if (personalShort && !teamShort) total.personalExit += 1;
          } else if (month >= cfg.review) {
            let windowSum = 0;
            const startIdx = Math.max(0, team.flowHistory.length - cfg.review);
            for (let q = startIdx; q < team.flowHistory.length; q++) windowSum += team.flowHistory[q];
            if (windowSum < -1e-7) {
              const reserve = teamFreeCash(team);
              const needReserve = 2 * mandatoryMonthly(team);
              if (reserve < needReserve - 1e-9) {
                team.alive = false;
                team.exitMonth = month;
                team.exitReason = 'changed';
                total.changed += 1;
                ma.changed += 1;
              }
            }
          }
        } else {
          if (teamShort) {
            team.alive = false;
            team.exitMonth = month;
            team.exitReason = 'broke';
            total.broke += 1;
            ma.broke += 1;
          } else if (month >= cfg.review) {
            let windowSum = 0;
            const startIdx = Math.max(0, team.flowHistory.length - cfg.review);
            for (let q = startIdx; q < team.flowHistory.length; q++) windowSum += team.flowHistory[q];
            if (windowSum < -1e-7) {
              const reserve = teamFreeCash(team);
              const needReserve = 2 * mandatoryMonthly(team);
              if (reserve < needReserve - 1e-9) {
                team.alive = false;
                team.exitMonth = month;
                team.exitReason = 'changed';
                total.changed += 1;
                ma.changed += 1;
              }
            }
          }
        }
      }

      if (team.pauseAtStart && team.pause > 0) {
        team.pause -= 1;
        if (team.pause < 0) team.pause = 0;
      }

      if (cfg.adaptive === 1 && active) {
        const chosenGood = team.chosenGood;
        const chosenSite = team.chosenSite;
        const successRatio = team.claimLots > 1e-12 ? Math.min(1, team.allocLots / team.claimLots) : 0;
        if (chosenSite >= 0 && chosenSite < team.siteScore.length) {
          team.siteScore[chosenSite] = 0.6 * team.siteScore[chosenSite] + 0.4 * successRatio;
        }
        const fam = chosenGood >= 0 && chosenGood < k ? goodFamily[chosenGood] : 0;
        const sr = currentSalesRatio[fam] !== undefined ? currentSalesRatio[fam] : 0.5;
        for (let g = 0; g < k; g++) {
          if (g === chosenGood) {
            team.prefs[g] = 0.6 * team.prefs[g] + 0.5 * successRatio + 0.5 * sr;
          } else {
            const gf = goodFamily[g] !== undefined ? goodFamily[g] : 0;
            const gsr = currentSalesRatio[gf] !== undefined ? currentSalesRatio[gf] : 0.5;
            team.prefs[g] = 0.85 * team.prefs[g] + 0.05 * (gsr - 0.5);
          }
        }
      }

      if (targetStoryActive && team.idx === storyTarget) {
        const cashNow = teamFreeCash(team);
        storySnaps.push({
          month,
          active,
          good: team.chosenGood,
          site: team.chosenSite >= 0 && sites[team.chosenSite] ? sites[team.chosenSite].id : -1,
          share: shareAmount,
          cash: cashNow,
          pot: team.pot,
          common: team.common,
          revenue,
          hard: monthHard,
          cut: monthCut,
          leisure: monthLeisure,
          gear: monthGear,
          remit: monthRemit,
          idle: !active,
          exit: team.exitReason
        });
      }
    }

    // Списание товара ушедших отрядов.
    let hasExitedNow = false;
    for (let ti = 0; ti < teams.length; ti++) {
      if (!teams[ti].alive && teams[ti].exitMonth === month) {
        hasExitedNow = true;
        break;
      }
    }
    if (hasExitedNow) {
      for (let i = 0; i < batches.length; i++) {
        const b = batches[i];
        if (b.qty <= 1e-9) continue;
        const owner = teams[b.owner];
        if (owner && !owner.alive && owner.exitMonth === month) {
          addWasted(b, b.qty);
        }
      }
      batches = batches.filter((b) => b.qty > 1e-9);
    }

    lastSalesRatio = currentSalesRatio;

    let inventoryEnd = 0;
    for (let i = 0; i < batches.length; i++) {
      if (batches[i].qty > 0) inventoryEnd += batches[i].qty;
    }
    let aliveEnd = 0;
    for (let i = 0; i < teams.length; i++) {
      if (teams[i].alive) aliveEnd += 1;
    }
    monthly.push({
      alive: aliveEnd,
      broke: ma.broke,
      changed: ma.changed,
      rawCash: ma.rawCash,
      inputCash: ma.inputCash,
      finalCash: ma.finalCash,
      exportCash: ma.exportCash,
      exported: ma.exported / LOT,
      surplus: ma.surplus / LOT,
      travel: ma.travel,
      hard: ma.hard,
      fees: ma.fees,
      inventory: inventoryEnd / LOT
    });
  }

  let alive = 0;
  let youngAlive = 0;
  let regularAlive = 0;
  let deepAlive = 0;
  let profitable = 0;
  let endCash = 0;
  let cashError = 0;
  const windowLen = Math.min(12, months);
  for (let i = 0; i < teams.length; i++) {
    const team = teams[i];
    if (team.alive) {
      alive += 1;
      if (team.type === 'young') youngAlive += 1;
      else if (team.type === 'regular') regularAlive += 1;
      else if (team.type === 'deep') deepAlive += 1;
      let lastSum = 0;
      const startIdx = Math.max(0, team.flowHistory.length - windowLen);
      for (let q = startIdx; q < team.flowHistory.length; q++) lastSum += team.flowHistory[q];
      if (lastSum >= -1e-7) profitable += 1;
    }
    const actualCash = teamFreeCash(team);
    endCash += actualCash;
    const expectedCash = team.startCash + team.borrowed +
      (team.cumRaw + team.cumInput + team.cumExport) -
      (team.cumFees + team.cumTravel + team.cumHard + team.cumLeisure +
        team.cumRemit + team.cumGear + team.cumRent + team.cumCare +
        team.cumAid + team.cumBribes + team.cumInterest + team.cumPrincipal);
    const ce = Math.abs(expectedCash - actualCash);
    if (ce > cashError) cashError = ce;
  }
  const expectedGlobalEnd = total.start + total.borrowed +
    (total.rawCash + total.inputCash + total.exportCash) -
    (total.fees + total.travel + total.hard + total.leisure + total.remit +
      total.gear + total.rent + total.care + total.aidCash + total.bribes +
      total.interest + total.principal);
  const globalCashErr = Math.abs(expectedGlobalEnd - endCash);
  if (globalCashErr > cashError) cashError = globalCashErr;
  total.end = endCash;
  total.alive = alive;
  total.youngAlive = youngAlive;
  total.regularAlive = regularAlive;
  total.deepAlive = deepAlive;
  total.profitable = profitable;
  total.cashError = cashError;

  let inventoryTotal = 0;
  const famInv = new Array(FAM).fill(0);
  for (let i = 0; i < batches.length; i++) {
    const b = batches[i];
    if (b.qty > 0) {
      inventoryTotal += b.qty;
      if (b.family >= 0 && b.family < FAM) famInv[b.family] += b.qty;
    }
  }
  total.inventory = inventoryTotal;

  let stockError = 0;
  for (let s = 0; s < sites.length; s++) {
    const site = sites[s];
    const expectedStock = site.cap + site.growthAdded - site.harvestedTotal;
    const err = Math.abs(expectedStock - site.stock);
    if (err > stockError) stockError = err;
  }
  for (let f = 0; f < FAM; f++) {
    const expectedInv = famStats.harvested[f] - famStats.raw[f] - famStats.inputs[f] -
      famStats.exported[f] - famStats.wasted[f];
    const err = Math.abs(expectedInv - famInv[f]) / LOT;
    if (err > stockError) stockError = err;
  }
  const expectedInvTotal = total.harvested - total.raw - total.inputs - total.exported - total.wasted;
  const totalInvErr = Math.abs(expectedInvTotal - inventoryTotal) / LOT;
  if (totalInvErr > stockError) stockError = totalInvErr;
  total.stockError = stockError;

  let story = '';
  if (storyNeeded && storySnaps.length > 0) {
    const lines = [];
    lines.push('seed 1847, grid, regular №' + (storyTarget + 1) + ', split=' + cfg.split + '.');
    const limit = Math.min(storySnaps.length, 12);
    for (let i = 0; i < limit; i++) {
      const s = storySnaps[i];
      const choice = s.active && s.good >= 0
        ? ('сорт ' + s.good + ' уч. ' + s.site)
        : 'простой';
      const shareTxt = splitOne
        ? ('доля общая, касса ' + s.cash.toFixed(1))
        : ('доля ' + s.share.toFixed(1) + ', касса ' + s.cash.toFixed(1));
      const needTxt = 'нужда ' + s.hard.toFixed(1) +
        ', досуг ' + s.leisure.toFixed(1) +
        ', перевод ' + s.remit.toFixed(1) +
        ', замена ' + s.gear.toFixed(1) +
        ', срез ' + s.cut.toFixed(1);
      const tailTxt = s.exit ? ('уход ' + s.exit) : 'жив';
      lines.push('М' + s.month + ': ' + choice + ', ' + shareTxt + ', ' + needTxt +
        ', выручка ' + s.revenue.toFixed(1) + ', ' + tailTxt + '.');
    }
    if (storySnaps.length > limit) {
      const last = storySnaps[storySnaps.length - 1];
      lines.push('Далее до М' + last.month + ': касса ' + last.cash.toFixed(1) +
        ', срез ' + last.cut.toFixed(1) + ', ' + (last.exit ? ('уход ' + last.exit) : 'жив') + '.');
    }
    story = lines.join(' ');
    if (story.length > 1600) story = story.slice(0, 1600);
  }

  const metrics = {
    alive: total.alive,
    broke: total.broke,
    changed: total.changed,
    personalExit: total.personalExit,
    youngAlive: total.youngAlive,
    regularAlive: total.regularAlive,
    deepAlive: total.deepAlive,
    teamMonths: total.teamMonths,
    activeMonths: total.activeMonths,
    profitable: total.profitable,
    rawCash: total.rawCash,
    inputCash: total.inputCash,
    exportCash: total.exportCash,
    finalCash: total.finalCash,
    fees: total.fees,
    travel: total.travel,
    hard: total.hard,
    leisure: total.leisure,
    gear: total.gear,
    remit: total.remit,
    cut: total.cut,
    rent: total.rent,
    care: total.care,
    aidCash: total.aidCash,
    bribes: total.bribes,
    interest: total.interest,
    principal: total.principal,
    borrowed: total.borrowed,
    start: total.start,
    end: total.end,
    harvested: total.harvested / LOT,
    raw: total.raw / LOT,
    inputs: total.inputs / LOT,
    exported: total.exported / LOT,
    wasted: total.wasted / LOT,
    inventory: total.inventory / LOT,
    surplus: total.surplus / LOT,
    agedSold: total.agedSold / LOT,
    stockError: total.stockError,
    cashError: total.cashError
  };
  return { metrics, monthly, story };
}
