import {
  create,
  advance,
  snapshot,
  restore,
  openDetailed,
  closeDetailed,
  detailAdvance,
  detailTakeCargo,
  detailSnapshot,
  TICKS_PER_DAY
} from './sim.mjs';

function fail(message) {
  throw new Error(message);
}

function ok(cond, message) {
  if (!cond) fail(message);
}

function eq(actual, expected, message) {
  if (actual !== expected) {
    fail(message + ": expected " + String(expected) + ", got " + String(actual));
  }
}

function deepCopy(value) {
  return JSON.parse(JSON.stringify(value));
}

function deepEqual(a, b) {
  if (a === b) return true;
  if (typeof a !== typeof b) return false;
  if (a === null || b === null) return false;
  if (Array.isArray(a) || Array.isArray(b)) {
    if (!Array.isArray(a) || !Array.isArray(b) || a.length !== b.length) return false;
    for (let i = 0; i < a.length; i++) {
      if (!deepEqual(a[i], b[i])) return false;
    }
    return true;
  }
  if (typeof a === "object") {
    const ka = Object.keys(a);
    const kb = Object.keys(b);
    if (ka.length !== kb.length) return false;
    for (let i = 0; i < ka.length; i++) {
      const key = ka[i];
      if (!Object.prototype.hasOwnProperty.call(b, key)) return false;
      if (!deepEqual(a[key], b[key])) return false;
    }
    const kc = Object.keys(b);
    if (ka.length !== kc.length) return false;
    return true;
  }
  return false;
}

function sameSnapshot(a, b, label) {
  if (!deepEqual(a, b)) fail(label + ": snapshots differ");
}

function throws(fn, label) {
  let caught = false;
  try {
    fn();
  } catch (err) {
    caught = true;
  }
  if (!caught) fail(label + ": expected an error");
}

function checkMassAndIds(s) {
  ok(s && typeof s === "object", "snapshot object");
  for (const key of ["day", "teams", "members", "sites", "creatures", "initial", "grown", "stock", "cargo", "delivered", "moves"]) {
    ok(typeof s[key] === "number" && Number.isInteger(s[key]), "root numeric field " + key);
  }
  ok(s.grown >= 0 && s.delivered >= 0 && s.moves >= 0, "non-negative totals");
  eq(s.initial + s.grown, s.stock + s.cargo + s.delivered, "mass identity");
  ok(Array.isArray(s.siteStates) && s.siteStates.length === s.sites, "site states length");
  ok(Array.isArray(s.teamStates) && s.teamStates.length === s.teams, "team states length");
  ok(Array.isArray(s.memberStates) && s.memberStates.length === s.members, "member states length");
  ok(Array.isArray(s.creatureStates) && s.creatureStates.length === s.creatures, "creature states length");
  const boundary = Math.floor(s.tick / 16) * 16;
  let capTotal = 0;
  let stockTotal = 0;
  for (let i = 0; i < s.siteStates.length; i++) {
    const site = s.siteStates[i];
    eq(site.id, i, "site id continuity");
    ok(site.level >= 0 && site.level < s.levels, "site level range");
    ok(site.cap > 0 && site.stock >= 0 && site.stock <= site.cap, "site stock bounds");
    eq(site.lastRegenTick, boundary, "site regen boundary");
    capTotal += site.cap;
    stockTotal += site.stock;
  }
  eq(capTotal, s.initial, "initial equals cap sum");
  eq(stockTotal, s.stock, "stock equals site sum");
  let carryTotal = 0;
  for (let i = 0; i < s.memberStates.length; i++) {
    const member = s.memberStates[i];
    eq(member.id, i, "member id continuity");
    ok(member.teamId >= 0 && member.teamId < s.teams, "member team range");
    ok(member.state === "active" || member.state === "injured", "member state");
    ok(member.capacity > 0 && member.carry >= 0 && member.carry <= member.capacity, "member carry bounds");
    if (member.state === "active") eq(member.recoverAt, 0, "active recovery zero");
    else ok(member.recoverAt > s.tick, "injured recovery future");
    carryTotal += member.carry;
  }
  eq(carryTotal, s.cargo, "cargo equals carry sum");
  const memberCountByTeam = new Array(s.teams).fill(0);
  for (let i = 0; i < s.memberStates.length; i++) memberCountByTeam[s.memberStates[i].teamId] += 1;
  for (let i = 0; i < s.teamStates.length; i++) {
    const team = s.teamStates[i];
    eq(team.id, i, "team id continuity");
    ok(team.nextTick > s.tick, "team schedule future");
    ok(memberCountByTeam[i] >= 1, "team has members");
    if (team.state === "moving") {
      eq(team.site, -1, "moving team not at site");
      ok(team.fromSite >= 0 && team.fromSite < s.sites, "moving team from range");
      ok(team.toSite >= 0 && team.toSite < s.sites, "moving team to range");
    } else {
      ok(team.site >= 0 && team.site < s.sites, "team site range");
      eq(team.fromSite, team.site, "stationary from matches site");
      eq(team.toSite, -1, "stationary to is minus one");
    }
  }
  for (let i = 0; i < s.creatureStates.length; i++) {
    const creature = s.creatureStates[i];
    eq(creature.id, i, "creature id continuity");
    ok(creature.site >= 0 && creature.site < s.sites, "creature site range");
    ok(creature.nextTick > s.tick, "creature schedule future");
  }
}

function countInjured(s) {
  let count = 0;
  for (let i = 0; i < s.memberStates.length; i++) {
    if (s.memberStates[i].state === "injured") count += 1;
  }
  return count;
}

export function test() {
  const passed = [];
  function run(name, fn) {
    if (passed.indexOf(name) !== -1) fail("duplicate test name " + name);
    fn();
    passed.push(name);
  }

  run("initial_contract_and_method_identity", function () {
    const cfg = { seed: 11, levels: 25, teams: 6, members: 10, sites: 120, creatures: 30 };
    const a = create(cfg, "tick");
    const b = create(cfg, "event");
    const sa = snapshot(a);
    const sb = snapshot(b);
    sameSnapshot(sa, sb, "initial methods");
    checkMassAndIds(sa);
    eq(sa.day, 0, "start day");
    eq(sa.teams, 6, "team count");
    eq(sa.members, 60, "member count");
    eq(sa.sites, 120, "site count");
    eq(sa.creatures, 30, "creature count");
    eq(sa.grown, 0, "start grown");
    eq(sa.cargo, 0, "start cargo");
    eq(sa.delivered, 0, "start delivered");
    eq(sa.moves, 0, "start moves");
    const byLevel = new Array(25).fill(0);
    for (let i = 0; i < sa.siteStates.length; i++) byLevel[sa.siteStates[i].level] += 1;
    eq(byLevel[24], 1, "bottom level single site");
    let sum = 0;
    for (let i = 0; i < byLevel.length; i++) sum += byLevel[i];
    eq(sum, 120, "level site sum");
    ok(byLevel[0] > byLevel[24], "entrance level denser");
    ok(!Object.prototype.hasOwnProperty.call(sa, "method"), "snapshot has no method field");
    for (let i = 0; i < 60; i++) eq(sa.memberStates[i].state, "active", "member active at start");
    throws(function () { create(cfg, "bogus"); }, "bad method");
    throws(function () { create({ seed: 1, levels: 25, teams: 1, members: 10, sites: 10, creatures: 0 }, "tick"); }, "sites below levels");
    throws(function () { create({ seed: 1, levels: 25, teams: 1, members: 10, sites: 30, creatures: -1 }, "tick"); }, "negative creatures");
    throws(function () { create({ seed: 1.5, levels: 25, teams: 1, members: 10, sites: 30, creatures: 0 }, "tick"); }, "fractional seed");
  });

  run("algorithm_equivalence_and_chunk_invariance", function () {
    for (const seed of [1, 7, 42]) {
      const cfg = { seed: seed, levels: 25, teams: 5, members: 10, sites: 80, creatures: 20 };
      const t1 = create(cfg, "tick");
      const e1 = create(cfg, "event");
      advance(t1, 1);
      advance(e1, 1);
      sameSnapshot(snapshot(t1), snapshot(e1), "seed " + seed + " day one");
      advance(t1, 29);
      advance(e1, 29);
      const s30 = snapshot(t1);
      sameSnapshot(s30, snapshot(e1), "seed " + seed + " day thirty");
      checkMassAndIds(s30);
      const beforeZero = deepCopy(s30);
      advance(t1, 0);
      advance(e1, 0);
      sameSnapshot(snapshot(t1), beforeZero, "zero advance tick seed " + seed);
      sameSnapshot(snapshot(e1), beforeZero, "zero advance event seed " + seed);
      const t2 = create(cfg, "tick");
      const e2 = create(cfg, "event");
      for (let k = 0; k < 30; k++) {
        advance(t2, 1);
        advance(e2, 1);
      }
      sameSnapshot(snapshot(t2), s30, "chunked tick seed " + seed);
      sameSnapshot(snapshot(e2), s30, "chunked event seed " + seed);
    }
  });

  run("mass_conservation_and_bounded_regeneration", function () {
    const cfg = { seed: 5, levels: 25, teams: 8, members: 10, sites: 100, creatures: 25 };
    const tickWorld = create(cfg, "tick");
    const eventWorld = create(cfg, "event");
    for (const chunk of [7, 13, 30]) {
      advance(tickWorld, chunk);
      advance(eventWorld, chunk);
      const ts = snapshot(tickWorld);
      const es = snapshot(eventWorld);
      sameSnapshot(ts, es, "mass run equal chunk " + chunk);
      checkMassAndIds(ts);
    }
    const emptyBase = snapshot(create({ seed: 3, levels: 25, teams: 0, members: 10, sites: 25, creatures: 0 }, "tick"));
    const modified = deepCopy(emptyBase);
    const cap0 = modified.siteStates[0].cap;
    modified.siteStates[0].stock = cap0 - 1;
    modified.stock = modified.initial - 1;
    modified.delivered = 1;
    modified.grown = 0;
    const wTick = restore(deepCopy(modified), "tick");
    const wEvent = restore(deepCopy(modified), "event");
    advance(wTick, 80);
    advance(wEvent, 80);
    const s80 = snapshot(wTick);
    sameSnapshot(s80, snapshot(wEvent), "regeneration methods equal");
    eq(s80.siteStates[0].stock, cap0, "site refilled to cap");
    eq(s80.grown, 1, "only missing unit grown");
    eq(s80.stock, s80.initial, "all sites full again");
    eq(s80.delivered, 1, "delivered preserved");
    checkMassAndIds(s80);
    advance(wTick, 80);
    const s160 = snapshot(wTick);
    eq(s160.grown, 1, "no growth over cap");
    eq(s160.siteStates[0].stock, cap0, "cap stays bounded");
    checkMassAndIds(s160);
  });

  run("teams_move_across_levels_and_keep_ids", function () {
    const cfg = { seed: 13, levels: 25, teams: 5, members: 10, sites: 100, creatures: 0 };
    const world = create(cfg, "tick");
    const start = snapshot(world);
    const teamLevelSeen = new Map();
    for (let i = 0; i < start.teamStates.length; i++) teamLevelSeen.set(i, new Set());
    let sawMoving = false;
    let sawDelivered = false;
    let sawDifferentLevel = false;
    for (let day = 0; day < 40; day++) {
      advance(world, 1);
      const s = snapshot(world);
      checkMassAndIds(s);
      if (s.delivered > 0) sawDelivered = true;
      for (let i = 0; i < s.teamStates.length; i++) {
        const team = s.teamStates[i];
        if (team.state === "moving") sawMoving = true;
        if (team.site >= 0) {
          const level = s.siteStates[team.site].level;
          const seen = teamLevelSeen.get(i);
          seen.add(level);
          if (seen.size > 1) sawDifferentLevel = true;
        }
      }
    }
    const finalSnap = snapshot(world);
    ok(sawMoving, "moving state observed");
    ok(sawDifferentLevel, "team changes level");
    ok(sawDelivered, "cargo delivered at entrance");
    ok(finalSnap.moves > 0, "moves counter positive");
    eq(finalSnap.members, 50, "member total stable");
  });

  run("restore_is_independent_and_supports_method_switch", function () {
    const cfg = { seed: 21, levels: 25, teams: 4, members: 10, sites: 70, creatures: 12 };
    const base = create(cfg, "tick");
    advance(base, 17);
    const before = snapshot(base);
    const parsed = JSON.parse(JSON.stringify(before));
    const rTick = restore(parsed, "tick");
    const rEvent = restore(parsed, "event");
    sameSnapshot(snapshot(rTick), before, "restore tick identical");
    sameSnapshot(snapshot(rEvent), before, "restore event identical");
    advance(rEvent, 11);
    sameSnapshot(snapshot(base), before, "original unaffected by restored advance");
    advance(base, 11);
    sameSnapshot(snapshot(base), snapshot(rEvent), "restored switched continuation");
    const eBase = create(cfg, "event");
    advance(eBase, 17);
    const switched = restore(JSON.parse(JSON.stringify(snapshot(eBase))), "tick");
    advance(switched, 11);
    sameSnapshot(snapshot(switched), snapshot(base), "event to tick continuation");
    const input = deepCopy(before);
    const rr = restore(input, "event");
    const rrSnap = snapshot(rr);
    ok(deepEqual(input, before), "restore does not mutate input");
    const outA = snapshot(rr);
    outA.siteStates[0].stock = 999999;
    outA.teamStates[0].nextTick = 999999;
    outA.memberStates[0].carry = 999999;
    sameSnapshot(snapshot(rr), rrSnap, "snapshot output independent");
    const sn1 = snapshot(base);
    const sn2 = snapshot(base);
    ok(sn1 !== sn2 && sn1.siteStates !== sn2.siteStates, "fresh snapshot arrays");
    sn1.siteStates[0].stock = 777777;
    sameSnapshot(snapshot(base), sn2, "mutating one snapshot does not change world");
  });

  run("detailed_transition_time_cargo_persist_and_single_owner", function () {
    const cfg = { seed: 8, levels: 25, teams: 5, members: 10, sites: 60, creatures: 5 };
    const world = create(cfg, "tick");
    const startSnap = snapshot(world);
    let deepTeam = null;
    for (let i = 0; i < startSnap.teamStates.length; i++) {
      const team = startSnap.teamStates[i];
      if (startSnap.siteStates[team.site].level >= 2) {
        deepTeam = team;
        break;
      }
    }
    ok(deepTeam !== null, "found team away from entrance");
    const siteId = deepTeam.site;
    const view = openDetailed(world, siteId);
    const ds = detailSnapshot(view);
    let hasTeam = false;
    for (let i = 0; i < ds.teams.length; i++) if (ds.teams[i].id === deepTeam.id) hasTeam = true;
    ok(hasTeam, "detailed view has team");
    eq(ds.siteId, siteId, "detailed site id");
    eq(ds.tick, 0, "detailed start tick");
    throws(function () { advance(world, 1); }, "advance blocked in detailed");
    throws(function () { snapshot(world); }, "snapshot blocked in detailed");
    throws(function () { openDetailed(world, siteId); }, "double open blocked");
    let teamView = null;
    for (let i = 0; i < view.teams.length; i++) if (view.teams[i].id === deepTeam.id) teamView = view.teams[i];
    ok(teamView !== null, "view team item");
    let memberView = null;
    for (let i = 0; i < teamView.members.length; i++) {
      const m = teamView.members[i];
      if (m.state === "active" && m.carry < m.capacity) {
        memberView = m;
        break;
      }
    }
    ok(memberView !== null && memberView !== undefined, "active member with free capacity");
    const stockBefore = view.site.stock;
    const carryBefore = memberView.carry;
    const loaded = detailTakeCargo(view, teamView.id, memberView.id, 1);
    eq(loaded, 1, "one unit loaded");
    eq(view.site.stock, stockBefore - 1, "stock reduced once");
    let teamAfterLoad = null;
    for (let i = 0; i < view.teams.length; i++) if (view.teams[i].id === teamView.id) teamAfterLoad = view.teams[i];
    let memberAfterLoad = null;
    for (let i = 0; i < teamAfterLoad.members.length; i++) {
      if (teamAfterLoad.members[i].id === memberView.id) memberAfterLoad = teamAfterLoad.members[i];
    }
    eq(memberAfterLoad.carry, carryBefore + 1, "carry increased once");
    const stockNow = view.site.stock;
    const carryNow = memberAfterLoad.carry;
    throws(function () { detailTakeCargo(view, teamView.id, memberView.id, 999); }, "oversize load rejected");
    eq(view.site.stock, stockNow, "rejected load leaves stock");
    let teamCheck = null;
    for (let i = 0; i < view.teams.length; i++) if (view.teams[i].id === teamView.id) teamCheck = view.teams[i];
    let memberCheck = null;
    for (let i = 0; i < teamCheck.members.length; i++) {
      if (teamCheck.members[i].id === memberView.id) memberCheck = teamCheck.members[i];
    }
    eq(memberCheck.carry, carryNow, "rejected load leaves carry");
    const beforeTick = view.tick;
    detailAdvance(view, TICKS_PER_DAY);
    eq(view.tick, beforeTick + TICKS_PER_DAY, "detailed time advanced");
    eq(view.day, 1, "detailed day advanced");
    eq(view.site.stock, stockBefore - 1, "site stock retains taken unit");
    let memberAfterDay = null;
    let teamStillThere = false;
    for (let i = 0; i < view.teams.length; i++) {
      if (view.teams[i].id === teamView.id) {
        teamStillThere = true;
        for (let k = 0; k < view.teams[i].members.length; k++) {
          if (view.teams[i].members[k].id === memberView.id) memberAfterDay = view.teams[i].members[k];
        }
      }
    }
    ok(teamStillThere, "focus team remains in district during day");
    ok(memberAfterDay !== null, "focus member remains in detailed view");
    eq(memberAfterDay.carry, carryBefore + 1, "taken cargo persists after detailed time");
    closeDetailed(view);
    const after = snapshot(world);
    eq(after.tick, 4, "world tick advanced once");
    eq(after.day, 1, "world day advanced once");
    checkMassAndIds(after);
    eq(after.siteStates[siteId].stock, view.site.stock, "snapshot matches detailed site stock");
    eq(after.memberStates[memberView.id].carry, carryBefore + 1, "snapshot matches detailed member carry");
    const worldEvent = restore(deepCopy(startSnap), "event");
    const viewEvent = openDetailed(worldEvent, siteId);
    detailTakeCargo(viewEvent, teamView.id, memberView.id, 1);
    detailAdvance(viewEvent, TICKS_PER_DAY);
    closeDetailed(viewEvent);
    sameSnapshot(snapshot(worldEvent), after, "detailed path tick equals event");
  });

  run("detailed_frequent_switching_no_double_tick", function () {
    const cfg = { seed: 17, levels: 25, teams: 5, members: 10, sites: 80, creatures: 10 };
    const directTick = create(cfg, "tick");
    const directEvent = create(cfg, "event");
    const switchTick = create(cfg, "tick");
    const switchEvent = create(cfg, "event");
    const before = snapshot(switchTick);
    for (let k = 0; k < 20; k++) {
      const v = openDetailed(switchTick, (k * 7) % cfg.sites);
      closeDetailed(v);
    }
    sameSnapshot(snapshot(switchTick), before, "open close without time leaves state");
    for (let day = 0; day < 8; day++) {
      advance(directTick, 1);
      advance(directEvent, 1);
      for (let q = 0; q < 4; q++) {
        const sid1 = (day * 4 + q) * 11 % cfg.sites;
        const v1 = openDetailed(switchTick, sid1);
        detailAdvance(v1, 1);
        closeDetailed(v1);
        const sid2 = (day * 4 + q) * 13 + 3;
        const v2 = openDetailed(switchEvent, sid2 % cfg.sites);
        detailAdvance(v2, 1);
        closeDetailed(v2);
      }
    }
    const finalTick = snapshot(switchTick);
    const finalEvent = snapshot(switchEvent);
    sameSnapshot(finalTick, snapshot(directTick), "frequent switch tick equals direct tick");
    sameSnapshot(finalEvent, snapshot(directEvent), "frequent switch event equals direct event");
    sameSnapshot(snapshot(directTick), snapshot(directEvent), "direct methods equal");
    sameSnapshot(finalTick, finalEvent, "detailed switches equal across methods");
    checkMassAndIds(finalTick);
  });

  run("empty_districts_and_zero_load", function () {
    const cfg = { seed: 9, levels: 25, teams: 2, members: 10, sites: 80, creatures: 5 };
    const world = create(cfg, "tick");
    const s = snapshot(world);
    const teamSites = new Set();
    const creatureSites = new Set();
    for (let i = 0; i < s.teamStates.length; i++) teamSites.add(s.teamStates[i].site);
    for (let i = 0; i < s.creatureStates.length; i++) creatureSites.add(s.creatureStates[i].site);
    let emptySite = -1;
    for (let i = 0; i < s.sites; i++) {
      if (!teamSites.has(i) && !creatureSites.has(i)) {
        emptySite = i;
        break;
      }
    }
    ok(emptySite >= 0, "found initially empty site");
    const view = openDetailed(world, emptySite);
    eq(view.teams.length, 0, "empty site has no teams");
    eq(view.creatures.length, 0, "empty site has no creatures");
    detailAdvance(view, 16);
    closeDetailed(view);
    const after = snapshot(world);
    checkMassAndIds(after);
    const cfgZero = { seed: 2, levels: 25, teams: 0, members: 10, sites: 25, creatures: 0 };
    const zEvent = create(cfgZero, "event");
    const zTick = create(cfgZero, "tick");
    advance(zEvent, 100);
    advance(zTick, 100);
    const sz = snapshot(zEvent);
    sameSnapshot(sz, snapshot(zTick), "zero load methods equal");
    checkMassAndIds(sz);
    eq(sz.teams, 0, "zero teams");
    eq(sz.members, 0, "zero members");
    eq(sz.moves, 0, "zero moves");
    eq(sz.grown, 0, "zero growth while full");
    eq(sz.stock, sz.initial, "stock stays initial");
    const zView = openDetailed(zEvent, 0);
    eq(zView.teams.length, 0, "zero load detailed empty teams");
    detailAdvance(zView, 4);
    closeDetailed(zView);
    checkMassAndIds(snapshot(zEvent));
  });

  run("simultaneous_competition_for_remaining_stock", function () {
    const cfg = { seed: 6, levels: 25, teams: 4, members: 10, sites: 30, creatures: 0 };
    const s = snapshot(create(cfg, "tick"));
    const siteId = 0;
    eq(s.siteStates[siteId].level, 0, "contested site at entrance");
    for (let i = 0; i < s.teamStates.length; i++) {
      const team = s.teamStates[i];
      team.site = siteId;
      team.fromSite = siteId;
      team.toSite = -1;
      team.state = "harvesting";
      team.nextTick = 1;
    }
    for (let i = 0; i < s.memberStates.length; i++) {
      s.memberStates[i].state = "active";
      s.memberStates[i].carry = 0;
      s.memberStates[i].recoverAt = 0;
    }
    eq(s.siteStates[siteId].cap >= 3, true, "enough cap for contest setup");
    s.siteStates[siteId].stock = 3;
    let stockSum = 0;
    for (let i = 0; i < s.siteStates.length; i++) stockSum += s.siteStates[i].stock;
    s.stock = stockSum;
    s.cargo = 0;
    s.grown = 0;
    s.delivered = s.initial - s.stock;
    const wTick = restore(deepCopy(s), "tick");
    const wEvent = restore(deepCopy(s), "event");
    const view = openDetailed(wTick, siteId);
    eq(view.teams.length, 4, "four teams at contested site");
    detailAdvance(view, 1);
    eq(view.site.stock, 0, "stock exhausted without negative value");
    eq(view.teams.length, 1, "only winner remains at site");
    eq(view.teams[0].id, 0, "lowest team id gets stock");
    eq(view.teams[0].cargo, 3, "winner carries all remaining units");
    for (let i = 0; i < view.teams[0].members.length; i++) {
      const m = view.teams[0].members[i];
      eq(m.carry, i < 3 ? 1 : 0, "deterministic per member distribution");
    }
    closeDetailed(view);
    const sTick = snapshot(wTick);
    checkMassAndIds(sTick);
    eq(sTick.siteStates[siteId].stock, 0, "snapshot stock zero");
    for (let i = 0; i < 10; i++) {
      eq(sTick.memberStates[i].carry, i < 3 ? 1 : 0, "team zero member carries");
      for (let j = 10; j < 40; j += 10) {
        ok(sTick.memberStates[j + i].carry === 0, "competitor carries nothing");
      }
    }
    eq(sTick.teamStates[0].state, "unloading", "winner starts unloading");
    for (let i = 1; i < 4; i++) {
      eq(sTick.teamStates[i].state, "moving", "competitor leaves after empty stock");
    }
    const ve = openDetailed(wEvent, siteId);
    detailAdvance(ve, 1);
    closeDetailed(ve);
    sameSnapshot(snapshot(wEvent), sTick, "competition tick equals event");
    advance(wTick, 1);
    advance(wEvent, 1);
    sameSnapshot(snapshot(wTick), snapshot(wEvent), "competition continuation equal");
    checkMassAndIds(snapshot(wTick));
  });

  run("same_mark_queue_and_input_order_canonical", function () {
    const cfg = { seed: 12, levels: 25, teams: 3, members: 10, sites: 40, creatures: 3 };
    const s = snapshot(create(cfg, "tick"));
    const siteId = 0;
    for (let i = 0; i < s.teamStates.length; i++) {
      s.teamStates[i].site = siteId;
      s.teamStates[i].fromSite = siteId;
      s.teamStates[i].toSite = -1;
      s.teamStates[i].state = "idle";
      s.teamStates[i].nextTick = 1;
    }
    for (let i = 0; i < s.creatureStates.length; i++) {
      s.creatureStates[i].site = siteId;
      s.creatureStates[i].nextTick = 1;
    }
    const canonical = restore(deepCopy(s), "event");
    advance(canonical, 1);
    const scrambled = deepCopy(s);
    scrambled.siteStates.reverse();
    scrambled.teamStates.reverse();
    scrambled.memberStates.reverse();
    scrambled.creatureStates.reverse();
    const wr = restore(scrambled, "event");
    const base = restore(deepCopy(s), "tick");
    sameSnapshot(snapshot(wr), snapshot(base), "restore canonicalizes input order");
    advance(wr, 1);
    sameSnapshot(snapshot(wr), snapshot(canonical), "same tick queue independent of input order");
    const ct = restore(deepCopy(s), "tick");
    advance(ct, 1);
    sameSnapshot(snapshot(ct), snapshot(canonical), "same mark queue tick equals event");
    const wView = restore(deepCopy(s), "event");
    const view = openDetailed(wView, siteId);
    eq(view.agenda.length, 6, "agenda has all same mark events");
    for (let i = 0; i < view.agenda.length; i++) {
      eq(view.agenda[i].tick, 1, "agenda mark");
      if (i < 3) eq(view.agenda[i].kind, "team", "teams before creatures");
      else eq(view.agenda[i].kind, "creature", "creatures after teams");
      eq(view.agenda[i].id, i < 3 ? i : i - 3, "agenda id order");
    }
    closeDetailed(view);
  });

  run("mass_meeting_creatures_injury_and_identity", function () {
    const cfg = { seed: 33, levels: 25, teams: 12, members: 10, sites: 60, creatures: 15 };
    const s = snapshot(create(cfg, "tick"));
    const siteId = 0;
    for (let i = 0; i < s.teamStates.length; i++) {
      s.teamStates[i].site = siteId;
      s.teamStates[i].fromSite = siteId;
      s.teamStates[i].toSite = -1;
      s.teamStates[i].state = "idle";
      s.teamStates[i].nextTick = 1;
    }
    for (let i = 0; i < s.creatureStates.length; i++) {
      s.creatureStates[i].site = siteId;
      s.creatureStates[i].nextTick = 1;
    }
    const wTick = restore(deepCopy(s), "tick");
    const wEvent = restore(deepCopy(s), "event");
    const view = openDetailed(wTick, siteId);
    eq(view.teams.length, 12, "all teams present");
    eq(view.creatures.length, 15, "all creatures present");
    detailAdvance(view, 1);
    eq(view.creatures.length, 0, "creatures wander away after meeting");
    closeDetailed(view);
    const s1 = snapshot(wTick);
    ok(countInjured(s1) > 0, "mass meeting injures some members");
    checkMassAndIds(s1);
    const ve = openDetailed(wEvent, siteId);
    detailAdvance(ve, 1);
    closeDetailed(ve);
    sameSnapshot(snapshot(wEvent), s1, "mass meeting tick equals event");
  });

  run("corrupted_snapshots_and_invalid_inputs_rejected", function () {
    const base = snapshot(create({ seed: 4, levels: 25, teams: 3, members: 10, sites: 40, creatures: 8 }, "tick"));
    ok(!!restore(deepCopy(base), "event"), "base snapshot restores");
    throws(function () { restore(null, "tick"); }, "null snapshot");
    throws(function () { restore("{}", "tick"); }, "string snapshot");
    throws(function () { restore(deepCopy(base), "bad"); }, "bad method");
    const cases = [];
    function addBad(label, mutate) {
      const x = deepCopy(base);
      mutate(x);
      cases.push({ label: label, value: x });
    }
    addBad("version", function (x) { x.version = 99; });
    addBad("mass break", function (x) { x.grown += 1; });
    addBad("stock sum mismatch", function (x) { x.stock += 1; x.grown += 1; });
    addBad("initial sum mismatch", function (x) { x.initial += 1; x.delivered += 1; });
    addBad("duplicate site id", function (x) { x.siteStates[1].id = x.siteStates[0].id; });
    addBad("duplicate team id", function (x) { x.teamStates[1].id = 0; });
    addBad("member id out of range", function (x) { x.memberStates[5].id = 99999; });
    addBad("member array length mismatch", function (x) { x.memberStates.pop(); });
    addBad("member unknown team", function (x) { x.memberStates[0].teamId = 99; });
    addBad("negative stock", function (x) { x.siteStates[0].stock = -1; });
    addBad("stock above cap", function (x) { x.siteStates[0].stock = x.siteStates[0].cap + 1; });
    addBad("carry above capacity", function (x) { x.memberStates[0].carry = x.memberStates[0].capacity + 1; });
    addBad("unknown team state", function (x) { x.teamStates[0].state = "flying"; });
    addBad("team site out of range", function (x) { x.teamStates[0].site = 999; });
    addBad("team next tick stale", function (x) { x.teamStates[0].nextTick = 0; });
    addBad("creature site out of range", function (x) { x.creatureStates[0].site = 999; });
    addBad("creature next tick stale", function (x) { x.creatureStates[0].nextTick = 0; });
    addBad("active member recovery set", function (x) { x.memberStates[0].recoverAt = 5; });
    addBad("injured member recovery stale", function (x) {
      x.memberStates[0].state = "injured";
      x.memberStates[0].recoverAt = 0;
    });
    addBad("site regen tick bad", function (x) { x.siteStates[0].lastRegenTick = 1; });
    addBad("day tick mismatch", function (x) { x.day = 5; });
    addBad("moving team off edge", function (x) {
      const t = x.teamStates[0];
      t.site = -1;
      t.fromSite = 0;
      t.toSite = 39;
      t.state = "moving";
      t.nextTick = 1;
    });
    addBad("creature array length mismatch", function (x) { x.creatureStates.pop(); });
    for (let i = 0; i < cases.length; i++) {
      const item = cases[i];
      throws(function () { restore(item.value, "tick"); }, "corrupt " + item.label);
    }
    throws(function () {
      create({ seed: 1, levels: 25, teams: -1, members: 10, sites: 40, creatures: 0 }, "tick");
    }, "negative teams");
    throws(function () {
      create({ seed: 1, levels: 25, teams: 1, members: 0, sites: 40, creatures: 0 }, "tick");
    }, "zero members");
    throws(function () {
      create({ seed: 1, levels: 0, teams: 1, members: 10, sites: 40, creatures: 0 }, "tick");
    }, "zero levels");
  });

  run("algorithm_comparison_multiple_seeds_and_loads", function () {
    const configs = [
      { seed: 101, levels: 25, teams: 5, members: 10, sites: 60, creatures: 12, days: 25 },
      { seed: 202, levels: 25, teams: 20, members: 10, sites: 180, creatures: 60, days: 12 },
      { seed: 303, levels: 25, teams: 50, members: 10, sites: 400, creatures: 120, days: 8 }
    ];
    for (let i = 0; i < configs.length; i++) {
      const cfg = configs[i];
      const tw = create(cfg, "tick");
      const ew = create(cfg, "event");
      advance(tw, cfg.days);
      advance(ew, cfg.days);
      const ts = snapshot(tw);
      const es = snapshot(ew);
      sameSnapshot(ts, es, "load seed " + cfg.seed);
      checkMassAndIds(ts);
    }
  });

  run("save_transfer_and_long_series_continuation", function () {
    const cfg = { seed: 77, levels: 25, teams: 3, members: 10, sites: 40, creatures: 8 };
    const wEvent = create(cfg, "event");
    advance(wEvent, 500);
    const mid = snapshot(wEvent);
    const midJson = JSON.stringify(mid);
    const contTick = restore(JSON.parse(midJson), "tick");
    advance(wEvent, 500);
    advance(contTick, 500);
    sameSnapshot(snapshot(wEvent), snapshot(contTick), "save transfer event to tick");
    const wTick = create(cfg, "tick");
    advance(wTick, 1000);
    sameSnapshot(snapshot(wTick), snapshot(wEvent), "full tick equals event after transfer");
    const cfgLong = { seed: 88, levels: 25, teams: 2, members: 10, sites: 30, creatures: 5 };
    const longA = create(cfgLong, "event");
    advance(longA, 5000);
    const half = JSON.stringify(snapshot(longA));
    const longB = restore(JSON.parse(half), "event");
    advance(longA, 5000);
    advance(longB, 5000);
    const sLong = snapshot(longA);
    sameSnapshot(sLong, snapshot(longB), "ten thousand day save continuation");
    checkMassAndIds(sLong);
    eq(sLong.day, 10000, "long day count");
  });

  run("detailed_api_validation_and_closed_lease", function () {
    const cfg = { seed: 19, levels: 25, teams: 2, members: 10, sites: 30, creatures: 0 };
    const world = create(cfg, "tick");
    const s = snapshot(world);
    const team = s.teamStates[0];
    const siteId = team.site;
    const view = openDetailed(world, siteId);
    throws(function () { detailAdvance(view, -1); }, "negative ticks");
    throws(function () { detailAdvance(view, 1.5); }, "fractional ticks");
    throws(function () { detailTakeCargo(view, team.id, 0, 0); }, "zero load");
    throws(function () { detailTakeCargo(view, team.id, 0, -1); }, "negative load");
    throws(function () { detailTakeCargo(view, team.id, 0, 1.5); }, "fractional load");
    throws(function () { detailTakeCargo(view, team.id, 0, 3); }, "capacity load");
    throws(function () { detailTakeCargo(view, team.id, 999, 1); }, "unknown member load");
    throws(function () { detailTakeCargo(view, 999, 0, 1); }, "unknown team load");
    closeDetailed(view);
    throws(function () { detailAdvance(view, 1); }, "closed view advance");
    throws(function () { detailTakeCargo(view, team.id, 0, 1); }, "closed view load");
    throws(function () { closeDetailed(view); }, "double close");
    const world2 = create(cfg, "tick");
    throws(function () { openDetailed(world2, -1); }, "negative site");
    throws(function () { openDetailed(world2, 30); }, "site out of range");
    throws(function () { openDetailed(world2, 1.5); }, "fractional site");
    throws(function () { detailSnapshot(null); }, "null detailed snapshot");
    const v2 = openDetailed(world2, s.teamStates[0].site);
    const ds1 = detailSnapshot(v2);
    ds1.site.stock = 123456;
    const ds2 = detailSnapshot(v2);
    ok(ds2.site.stock !== 123456, "detailed snapshot independent");
    closeDetailed(v2);
  });

  run("injury_recovery_and_team_wait_schedule", function () {
    const cfg = { seed: 24, levels: 25, teams: 2, members: 10, sites: 30, creatures: 0 };
    const base = snapshot(create(cfg, "tick"));
    for (let i = 0; i < base.memberStates.length; i++) {
      if (base.memberStates[i].teamId === 0) {
        base.memberStates[i].state = "injured";
        base.memberStates[i].recoverAt = 8;
        base.memberStates[i].carry = 0;
      }
    }
    const wTick = restore(deepCopy(base), "tick");
    const wEvent = restore(deepCopy(base), "event");
    advance(wTick, 1);
    const s1 = snapshot(wTick);
    checkMassAndIds(s1);
    eq(s1.teamStates[0].state, "resting", "team waits while all injured");
    eq(s1.teamStates[0].nextTick, 8, "wake at earliest recovery");
    for (let i = 0; i < 10; i++) {
      eq(s1.memberStates[i].state, "injured", "still injured before recovery");
      eq(s1.memberStates[i].recoverAt, 8, "recovery mark kept");
    }
    advance(wTick, 1);
    const s2 = snapshot(wTick);
    checkMassAndIds(s2);
    for (let i = 0; i < 10; i++) {
      eq(s2.memberStates[i].state, "active", "members recover");
      eq(s2.memberStates[i].recoverAt, 0, "recovery marker cleared");
    }
    eq(s2.teamStates[0].state, "harvesting", "team resumes work at recovery mark");
    advance(wEvent, 2);
    sameSnapshot(snapshot(wEvent), s2, "recovery tick equals event");
  });

  run("detail_mass_meeting_and_zero_tick_refresh", function () {
    const cfg = { seed: 55, levels: 25, teams: 6, members: 10, sites: 50, creatures: 6 };
    const s = snapshot(create(cfg, "tick"));
    const siteId = 0;
    for (let i = 0; i < s.teamStates.length; i++) {
      s.teamStates[i].site = siteId;
      s.teamStates[i].fromSite = siteId;
      s.teamStates[i].toSite = -1;
      s.teamStates[i].state = "idle";
      s.teamStates[i].nextTick = 1;
    }
    for (let i = 0; i < s.creatureStates.length; i++) {
      s.creatureStates[i].site = siteId;
      s.creatureStates[i].nextTick = 1;
    }
    const w = restore(deepCopy(s), "tick");
    const view = openDetailed(w, siteId);
    const before = detailSnapshot(view);
    detailAdvance(view, 0);
    const after = detailSnapshot(view);
    sameSnapshot(after, before, "zero detailed advance keeps state");
    eq(after.teams.length, 6, "detailed mass meeting teams");
    eq(after.members, undefined, "no extra field");
    detailAdvance(view, TICKS_PER_DAY);
    closeDetailed(view);
    const end = snapshot(w);
    checkMassAndIds(end);
    ok(countInjured(end) > 0, "detailed meeting injures members");
  });

  return passed;
}
