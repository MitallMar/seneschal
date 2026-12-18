// Техническая модель фоновой жизни лабиринта.
// Внешнее время - целые игровые дни. Внутренняя точность - четверть дня (4 такта).
// Два алгоритма: "tick" (пересчёт каждого такта) и "event" (очередь событий
// с ленивым пересчётом отрастания мест и восстановления участников).

const VERSION = 1;
const TICKS_PER_DAY = 4;
const HORIZONTAL_TICKS = 2;
const VERTICAL_TICKS = 4;
const HARVEST_TICKS = 4;
const UNLOAD_TICKS = 2;
const REST_TICKS = 4;
const SITE_REGEN_EVERY = 16;
const SITE_REGEN_AMOUNT = 2;
const CREATURE_INTERVAL = 16;
const INJURE_BASE = 8;
const INJURE_SPAN = 9;
const MEMBER_CAPACITY = 2;
const TEAM_PHASE = 0;
const CREATURE_PHASE = 1;
const ID_LIMIT = 1048576;
const KEY_STRIDE = ID_LIMIT * 2;
const WORLD_TAG = {};

function fail(message) {
  throw new Error(message);
}

function ensure(cond, message) {
  if (!cond) throw new Error(message);
}

function isInt(value) {
  return typeof value === "number" && Number.isInteger(value);
}

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function checkMethod(method) {
  if (method !== "tick" && method !== "event") {
    fail("method must be tick or event");
  }
}

function mix32(value) {
  let x = value | 0;
  x ^= x >>> 16;
  x = Math.imul(x, 0x7feb352d);
  x ^= x >>> 15;
  x = Math.imul(x, 0x846ca68b);
  x ^= x >>> 16;
  return x >>> 0;
}

function hash3(seed, a, b, c) {
  let h = mix32((seed | 0) ^ 0x9e3779b9);
  h = mix32(h ^ (a | 0));
  h = mix32(h ^ Math.imul(b | 0, 0x85ebca6b));
  h = mix32(h ^ Math.imul(c | 0, 0xc2b2ae35));
  return h >>> 0;
}

function levelCounts(levels, sites) {
  const counts = new Array(levels).fill(1);
  if (levels === 1) {
    counts[0] = sites;
    return counts;
  }
  const remaining = sites - levels;
  if (remaining === 0) return counts;
  let sumW = 0;
  for (let i = 0; i < levels - 1; i++) sumW += levels - i;
  const extras = new Array(levels - 1).fill(0);
  let used = 0;
  for (let i = 0; i < levels - 1; i++) {
    const quota = Math.floor((remaining * (levels - i)) / sumW);
    extras[i] = quota;
    used += quota;
  }
  let left = remaining - used;
  const order = [];
  for (let i = 0; i < levels - 1; i++) order.push(i);
  order.sort(function (a, b) {
    const ra = (remaining * (levels - a)) % sumW;
    const rb = (remaining * (levels - b)) % sumW;
    if (rb !== ra) return rb - ra;
    return a - b;
  });
  for (let k = 0; k < left; k++) {
    extras[order[k]] += 1;
  }
  for (let i = 0; i < levels - 1; i++) counts[i] = 1 + extras[i];
  counts[levels - 1] = 1;
  return counts;
}

function attachGraph(levels, sites, siteList) {
  const counts = levelCounts(levels, sites);
  const starts = new Array(levels);
  let cursor = 0;
  for (let l = 0; l < levels; l++) {
    starts[l] = cursor;
    const count = counts[l];
    for (let k = 0; k < count; k++) {
      const id = cursor + k;
      if (siteList[id].level !== l) fail("site level mismatch");
      siteList[id].neighbors = [];
    }
    cursor += count;
  }
  if (cursor !== sites) fail("site count mismatch");
  function addEdge(a, b) {
    siteList[a].neighbors.push(b);
    siteList[b].neighbors.push(a);
  }
  for (let l = 0; l < levels; l++) {
    const start = starts[l];
    const count = counts[l];
    for (let k = 0; k + 1 < count; k++) addEdge(start + k, start + k + 1);
  }
  for (let l = 1; l < levels; l++) {
    const childStart = starts[l];
    const childCount = counts[l];
    const parentStart = starts[l - 1];
    const parentCount = counts[l - 1];
    for (let k = 0; k < childCount; k++) {
      const parent = parentStart + Math.floor((k * parentCount) / childCount);
      addEdge(childStart + k, parent);
    }
  }
  for (let i = 0; i < sites; i++) {
    siteList[i].neighbors.sort(function (a, b) { return a - b; });
  }
  return { counts: counts, starts: starts };
}

function edgeTicks(a, b) {
  return a.level === b.level ? HORIZONTAL_TICKS : VERTICAL_TICKS;
}

function encodeEvent(tick, phase, id) {
  return (tick * 2 + phase) * ID_LIMIT + id;
}

function heapPush(heap, key) {
  let i = heap.length;
  heap.push(key);
  while (i > 0) {
    const p = (i - 1) >> 1;
    if (heap[p] <= key) break;
    heap[i] = heap[p];
    i = p;
  }
  heap[i] = key;
}

function heapPop(heap) {
  const top = heap[0];
  const last = heap.pop();
  const n = heap.length;
  if (n > 0) {
    let i = 0;
    while (true) {
      let child = i * 2 + 1;
      if (child >= n) break;
      const right = child + 1;
      if (right < n && heap[right] < heap[child]) child = right;
      if (heap[child] >= last) break;
      heap[i] = heap[child];
      i = child;
    }
    heap[i] = last;
  }
  return top;
}

function buildHeap(world) {
  const heap = [];
  for (let i = 0; i < world.teams.length; i++) {
    const team = world.teams[i];
    heapPush(heap, encodeEvent(team.nextTick, TEAM_PHASE, team.id));
  }
  for (let i = 0; i < world.creatures.length; i++) {
    const creature = world.creatures[i];
    heapPush(heap, encodeEvent(creature.nextTick, CREATURE_PHASE, creature.id));
  }
  world.heap = heap;
}

function syncSite(world, site, time) {
  const boundary = Math.floor(time / SITE_REGEN_EVERY) * SITE_REGEN_EVERY;
  if (boundary > site.lastRegenTick) {
    const steps = (boundary - site.lastRegenTick) / SITE_REGEN_EVERY;
    if (site.stock < site.cap) {
      const add = Math.min(site.cap - site.stock, steps * SITE_REGEN_AMOUNT);
      if (add > 0) {
        site.stock += add;
        world.stockTotal += add;
        world.grown += add;
      }
    }
    site.lastRegenTick = boundary;
  }
}

function syncTeamMembers(world, team, time) {
  for (let k = 0; k < team.members.length; k++) {
    const member = world.members[team.members[k]];
    if (member.state !== "active" && member.recoverAt <= time) {
      member.state = "active";
      member.recoverAt = 0;
    }
  }
}

function scheduleTeam(world, team, state, nextTick) {
  team.state = state;
  team.nextTick = nextTick;
  if (world.method === "event") {
    heapPush(world.heap, encodeEvent(nextTick, TEAM_PHASE, team.id));
  }
}

function scheduleCreature(world, creature, nextTick) {
  creature.nextTick = nextTick;
  if (world.method === "event") {
    heapPush(world.heap, encodeEvent(nextTick, CREATURE_PHASE, creature.id));
  }
}

function teamStats(world, team) {
  let cargo = 0;
  let activeCount = 0;
  let activeFree = 0;
  let minRecover = Infinity;
  for (let k = 0; k < team.members.length; k++) {
    const member = world.members[team.members[k]];
    cargo += member.carry;
    if (member.state === "active") {
      activeCount += 1;
      const free = member.capacity - member.carry;
      if (free > 0) activeFree += free;
    } else if (member.recoverAt < minRecover) {
      minRecover = member.recoverAt;
    }
  }
  return { cargo: cargo, activeCount: activeCount, activeFree: activeFree, minRecover: minRecover };
}

function beginMove(world, team, dest, time) {
  const origin = team.site;
  const cost = edgeTicks(world.sites[origin], world.sites[dest]);
  team.fromSite = origin;
  team.toSite = dest;
  team.site = -1;
  scheduleTeam(world, team, "moving", time + cost);
}

function startAscend(world, team, site, time) {
  const neighbors = site.neighbors;
  let dest = -1;
  let bestLevel = Infinity;
  for (let k = 0; k < neighbors.length; k++) {
    const nb = neighbors[k];
    const level = world.sites[nb].level;
    if (level < site.level && level < bestLevel) {
      bestLevel = level;
      dest = nb;
    }
  }
  if (dest < 0) {
    if (neighbors.length === 0) {
      const boundary = (Math.floor(time / SITE_REGEN_EVERY) + 1) * SITE_REGEN_EVERY;
      scheduleTeam(world, team, "resting", boundary > time ? boundary : time + 1);
      return;
    }
    dest = neighbors[0];
  }
  beginMove(world, team, dest, time);
}

function chooseNeighbor(world, team, site, time) {
  const neighbors = site.neighbors;
  if (neighbors.length === 0) return -1;
  let best = -1;
  let bestStock = -1;
  for (let k = 0; k < neighbors.length; k++) {
    const nb = neighbors[k];
    const other = world.sites[nb];
    syncSite(world, other, time);
    if (other.stock > bestStock) {
      bestStock = other.stock;
      best = nb;
    } else if (other.stock === bestStock && nb < best) {
      best = nb;
    }
  }
  if (bestStock > 0) return best;
  const idx = hash3(world.seed, team.id, time, 137) % neighbors.length;
  return neighbors[idx];
}

function decideTeam(world, team, time) {
  syncTeamMembers(world, team, time);
  const stats = teamStats(world, team);
  if (stats.activeCount === 0) {
    const wake = stats.minRecover > time ? stats.minRecover : time + 1;
    scheduleTeam(world, team, "resting", wake);
    return;
  }
  const site = world.sites[team.site];
  if (site.level === 0 && stats.cargo > 0) {
    scheduleTeam(world, team, "unloading", time + UNLOAD_TICKS);
    return;
  }
  if (stats.activeFree === 0) {
    if (site.level === 0) {
      scheduleTeam(world, team, "unloading", time + UNLOAD_TICKS);
    } else {
      startAscend(world, team, site, time);
    }
    return;
  }
  syncSite(world, site, time);
  if (site.stock > 0) {
    scheduleTeam(world, team, "harvesting", time + HARVEST_TICKS);
    return;
  }
  if (stats.cargo > 0) {
    if (site.level === 0) {
      scheduleTeam(world, team, "unloading", time + UNLOAD_TICKS);
    } else {
      startAscend(world, team, site, time);
    }
    return;
  }
  const nb = chooseNeighbor(world, team, site, time);
  if (nb < 0) {
    const boundary = (Math.floor(time / SITE_REGEN_EVERY) + 1) * SITE_REGEN_EVERY;
    scheduleTeam(world, team, "resting", boundary > time ? boundary : time + 1);
    return;
  }
  beginMove(world, team, nb, time);
}

function arriveTeam(world, team, time) {
  const dest = team.toSite;
  team.site = dest;
  team.fromSite = dest;
  team.toSite = -1;
  world.moves += 1;
  decideTeam(world, team, time);
}

function completeHarvest(world, team, time) {
  const site = world.sites[team.site];
  syncSite(world, site, time);
  syncTeamMembers(world, team, time);
  for (let k = 0; k < team.members.length && site.stock > 0; k++) {
    const member = world.members[team.members[k]];
    if (member.state === "active" && member.carry < member.capacity) {
      member.carry += 1;
      site.stock -= 1;
      world.stockTotal -= 1;
      world.cargoTotal += 1;
    }
  }
  decideTeam(world, team, time);
}

function completeUnload(world, team, time) {
  syncTeamMembers(world, team, time);
  let amount = 0;
  for (let k = 0; k < team.members.length; k++) {
    const member = world.members[team.members[k]];
    if (member.carry > 0) {
      amount += member.carry;
      member.carry = 0;
    }
  }
  if (amount > 0) {
    world.delivered += amount;
    world.cargoTotal -= amount;
  }
  scheduleTeam(world, team, "resting", time + REST_TICKS);
}

function wakeTeam(world, team, time) {
  syncTeamMembers(world, team, time);
  const stats = teamStats(world, team);
  if (stats.activeCount === 0) {
    const wake = stats.minRecover > time ? stats.minRecover : time + 1;
    scheduleTeam(world, team, "resting", wake);
    return;
  }
  decideTeam(world, team, time);
}

function handleTeamEvent(world, team, time) {
  switch (team.state) {
    case "idle":
      decideTeam(world, team, time);
      break;
    case "moving":
      arriveTeam(world, team, time);
      break;
    case "harvesting":
      completeHarvest(world, team, time);
      break;
    case "unloading":
      completeUnload(world, team, time);
      break;
    case "resting":
      wakeTeam(world, team, time);
      break;
    default:
      fail("bad team state");
  }
}

function handleCreatureEvent(world, creature, time) {
  const site = world.sites[creature.site];
  for (let ti = 0; ti < world.teams.length; ti++) {
    const team = world.teams[ti];
    if (team.site !== creature.site) continue;
    if ((hash3(world.seed, creature.id, time, 100 + team.id) & 3) !== 0) continue;
    syncTeamMembers(world, team, time);
    const active = [];
    for (let k = 0; k < team.members.length; k++) {
      const member = world.members[team.members[k]];
      if (member.state === "active") active.push(member.id);
    }
    if (active.length === 0) continue;
    const pick = active[hash3(world.seed, creature.id, time, 200 + team.id) % active.length];
    const victim = world.members[pick];
    victim.state = "injured";
    victim.recoverAt = time + INJURE_BASE + (hash3(world.seed, creature.id, time, 300 + victim.id) % INJURE_SPAN);
  }
  const neighbors = site.neighbors;
  if (neighbors.length > 0) {
    const idx = hash3(world.seed, creature.id, time, 131) % neighbors.length;
    creature.site = neighbors[idx];
  }
  scheduleCreature(world, creature, time + CREATURE_INTERVAL);
}

function advanceTicksTick(world, target) {
  if (target <= world.tick) return;
  const sites = world.sites;
  const teams = world.teams;
  const members = world.members;
  const creatures = world.creatures;
  for (let t = world.tick + 1; t <= target; t++) {
    if (t % SITE_REGEN_EVERY === 0) {
      for (let i = 0; i < sites.length; i++) {
        const site = sites[i];
        site.lastRegenTick = t;
        if (site.stock < site.cap) {
          const add = Math.min(SITE_REGEN_AMOUNT, site.cap - site.stock);
          if (add > 0) {
            site.stock += add;
            world.stockTotal += add;
            world.grown += add;
          }
        }
      }
    }
    for (let ti = 0; ti < teams.length; ti++) {
      const team = teams[ti];
      for (let k = 0; k < team.members.length; k++) {
        const member = members[team.members[k]];
        if (member.state !== "active" && member.recoverAt <= t) {
          member.state = "active";
          member.recoverAt = 0;
        }
      }
    }
    for (let ti = 0; ti < teams.length; ti++) {
      const team = teams[ti];
      if (team.nextTick === t) handleTeamEvent(world, team, t);
    }
    for (let ci = 0; ci < creatures.length; ci++) {
      const creature = creatures[ci];
      if (creature.nextTick === t) handleCreatureEvent(world, creature, t);
    }
    world.tick = t;
  }
}

function advanceTicksEvent(world, target) {
  if (target <= world.tick) return;
  const heap = world.heap;
  while (heap.length > 0) {
    const key = heap[0];
    const t = Math.floor(key / KEY_STRIDE);
    if (t > target) break;
    heapPop(heap);
    const rem = key - t * KEY_STRIDE;
    let phase = TEAM_PHASE;
    let id = rem;
    if (rem >= ID_LIMIT) {
      phase = CREATURE_PHASE;
      id = rem - ID_LIMIT;
    }
    world.tick = t;
    if (phase === TEAM_PHASE) {
      handleTeamEvent(world, world.teams[id], t);
    } else {
      handleCreatureEvent(world, world.creatures[id], t);
    }
  }
  world.tick = target;
  for (let i = 0; i < world.sites.length; i++) {
    syncSite(world, world.sites[i], target);
  }
  for (let ti = 0; ti < world.teams.length; ti++) {
    syncTeamMembers(world, world.teams[ti], target);
  }
}

function checkWorld(world) {
  if (!world || world._sim !== WORLD_TAG) fail("not a world");
}

function buildSnapshot(world) {
  const siteStates = new Array(world.sites.length);
  for (let i = 0; i < world.sites.length; i++) {
    const site = world.sites[i];
    siteStates[i] = {
      id: site.id,
      level: site.level,
      cap: site.cap,
      stock: site.stock,
      lastRegenTick: site.lastRegenTick
    };
  }
  const teamStates = new Array(world.teams.length);
  for (let i = 0; i < world.teams.length; i++) {
    const team = world.teams[i];
    teamStates[i] = {
      id: team.id,
      site: team.site,
      fromSite: team.fromSite,
      toSite: team.toSite,
      state: team.state,
      nextTick: team.nextTick
    };
  }
  const memberStates = new Array(world.members.length);
  for (let i = 0; i < world.members.length; i++) {
    const member = world.members[i];
    memberStates[i] = {
      id: member.id,
      teamId: member.teamId,
      state: member.state,
      carry: member.carry,
      capacity: member.capacity,
      recoverAt: member.recoverAt
    };
  }
  const creatureStates = new Array(world.creatures.length);
  for (let i = 0; i < world.creatures.length; i++) {
    const creature = world.creatures[i];
    creatureStates[i] = {
      id: creature.id,
      site: creature.site,
      nextTick: creature.nextTick
    };
  }
  return {
    version: VERSION,
    seed: world.seed,
    levels: world.levels,
    tick: world.tick,
    day: Math.floor(world.tick / TICKS_PER_DAY),
    teams: world.teams.length,
    members: world.members.length,
    sites: world.sites.length,
    creatures: world.creatures.length,
    initial: world.initial,
    grown: world.grown,
    stock: world.stockTotal,
    cargo: world.cargoTotal,
    delivered: world.delivered,
    moves: world.moves,
    siteStates: siteStates,
    teamStates: teamStates,
    memberStates: memberStates,
    creatureStates: creatureStates
  };
}

export function create(config, method) {
  checkMethod(method);
  ensure(isPlainObject(config), "config must be an object");
  const seed = config.seed === undefined ? 0 : config.seed;
  const levels = config.levels === undefined ? 25 : config.levels;
  const teamsPerConfig = config.teams;
  const membersPerTeam = config.members === undefined ? 10 : config.members;
  const sitesCount = config.sites;
  const creaturesCount = config.creatures === undefined ? 0 : config.creatures;
  ensure(isInt(seed) && Number.isSafeInteger(seed), "seed must be integer");
  ensure(isInt(levels) && levels >= 1, "levels must be positive integer");
  ensure(isInt(teamsPerConfig) && teamsPerConfig >= 0 && teamsPerConfig < ID_LIMIT, "teams must be non-negative integer");
  ensure(isInt(membersPerTeam) && membersPerTeam >= 1, "members must be positive integer");
  ensure(isInt(sitesCount) && sitesCount >= levels, "sites must be integer at least levels");
  ensure(isInt(creaturesCount) && creaturesCount >= 0 && creaturesCount < ID_LIMIT, "creatures must be non-negative integer");
  const counts = levelCounts(levels, sitesCount);
  const sites = new Array(sitesCount);
  const starts = new Array(levels);
  let cursor = 0;
  for (let l = 0; l < levels; l++) {
    starts[l] = cursor;
    for (let k = 0; k < counts[l]; k++) {
      const id = cursor;
      const cap = 16 + (levels - l) + (hash3(seed, id, 17, 0) % 9);
      sites[id] = { id: id, level: l, cap: cap, stock: cap, lastRegenTick: 0, neighbors: [] };
      cursor += 1;
    }
  }
  attachGraph(levels, sitesCount, sites);
  const totalMembers = teamsPerConfig * membersPerTeam;
  const teams = new Array(teamsPerConfig);
  const members = new Array(totalMembers);
  let initial = 0;
  for (let i = 0; i < sites.length; i++) initial += sites[i].cap;
  for (let t = 0; t < teamsPerConfig; t++) {
    let level;
    if (levels === 1) level = 0;
    else if (teamsPerConfig === 1) level = hash3(seed, t, 23, 0) % levels;
    else level = Math.floor((t * (levels - 1)) / (teamsPerConfig - 1));
    const siteId = starts[level] + (hash3(seed, t, 29, 0) % counts[level]);
    const memberIds = [];
    for (let j = 0; j < membersPerTeam; j++) {
      const mid = t * membersPerTeam + j;
      members[mid] = {
        id: mid,
        teamId: t,
        state: "active",
        carry: 0,
        capacity: MEMBER_CAPACITY,
        recoverAt: 0
      };
      memberIds.push(mid);
    }
    teams[t] = {
      id: t,
      site: siteId,
      fromSite: siteId,
      toSite: -1,
      state: "idle",
      nextTick: 1 + (hash3(seed, t, 53, 0) % TICKS_PER_DAY),
      members: memberIds
    };
  }
  const creatures = new Array(creaturesCount);
  const levelWeights = new Array(levels);
  let totalWeight = 0;
  for (let l = 0; l < levels; l++) {
    const weight = counts[l] * (levels - l);
    levelWeights[l] = weight;
    totalWeight += weight;
  }
  for (let c = 0; c < creaturesCount; c++) {
    let r = hash3(seed, c, 41, 0) % totalWeight;
    let level = 0;
    let acc = 0;
    for (let l = 0; l < levels; l++) {
      acc += levelWeights[l];
      if (r < acc) {
        level = l;
        break;
      }
    }
    const siteId = starts[level] + (hash3(seed, c, 43, 0) % counts[level]);
    creatures[c] = {
      id: c,
      site: siteId,
      nextTick: 1 + (hash3(seed, c, 47, 0) % CREATURE_INTERVAL)
    };
  }
  const world = {
    _sim: WORLD_TAG,
    method: method,
    seed: seed,
    levels: levels,
    tick: 0,
    sites: sites,
    teams: teams,
    members: members,
    creatures: creatures,
    initial: initial,
    grown: 0,
    stockTotal: initial,
    cargoTotal: 0,
    delivered: 0,
    moves: 0,
    heap: [],
    detailOpen: false,
    detailToken: null
  };
  if (method === "event") buildHeap(world);
  return world;
}

export function advance(world, days) {
  checkWorld(world);
  ensure(isInt(days) && days >= 0, "days must be non-negative integer");
  if (world.detailOpen) fail("world is held by detailed view");
  const target = world.tick + days * TICKS_PER_DAY;
  ensure(Number.isSafeInteger(target), "time overflow");
  if (world.method === "tick") advanceTicksTick(world, target);
  else advanceTicksEvent(world, target);
  return world;
}

export function snapshot(world) {
  checkWorld(world);
  if (world.detailOpen) fail("cannot snapshot while detailed view is open");
  return buildSnapshot(world);
}

function validateInt(value, label, min, max) {
  ensure(isInt(value), label + " must be integer");
  if (min !== undefined) ensure(value >= min, label + " is too small");
  if (max !== undefined) ensure(value <= max, label + " is too large");
  return value;
}

export function restore(data, method) {
  checkMethod(method);
  ensure(isPlainObject(data), "snapshot must be an object");
  validateInt(data.version, "version");
  ensure(data.version === VERSION, "unsupported version");
  validateInt(data.seed, "seed");
  ensure(Number.isSafeInteger(data.seed), "seed must be safe integer");
  validateInt(data.levels, "levels", 1);
  validateInt(data.tick, "tick", 0);
  validateInt(data.day, "day", 0);
  ensure(data.day === Math.floor(data.tick / TICKS_PER_DAY), "day mismatch");
  validateInt(data.teams, "teams", 0, ID_LIMIT - 1);
  validateInt(data.members, "members", 0);
  validateInt(data.sites, "sites", 1);
  validateInt(data.creatures, "creatures", 0, ID_LIMIT - 1);
  ensure(data.sites >= data.levels, "sites below levels");
  validateInt(data.initial, "initial", 0);
  validateInt(data.grown, "grown", 0);
  validateInt(data.stock, "stock", 0);
  validateInt(data.cargo, "cargo", 0);
  validateInt(data.delivered, "delivered", 0);
  validateInt(data.moves, "moves", 0);
  const siteCount = data.sites;
  const teamCount = data.teams;
  const memberCount = data.members;
  const creatureCount = data.creatures;
  ensure(Array.isArray(data.siteStates) && data.siteStates.length === siteCount, "bad siteStates");
  ensure(Array.isArray(data.teamStates) && data.teamStates.length === teamCount, "bad teamStates");
  ensure(Array.isArray(data.memberStates) && data.memberStates.length === memberCount, "bad memberStates");
  ensure(Array.isArray(data.creatureStates) && data.creatureStates.length === creatureCount, "bad creatureStates");
  ensure(teamCount === 0 ? memberCount === 0 : memberCount >= teamCount, "bad member total");
  const boundary = Math.floor(data.tick / SITE_REGEN_EVERY) * SITE_REGEN_EVERY;
  const sites = new Array(siteCount);
  for (let i = 0; i < siteCount; i++) sites[i] = null;
  let capTotal = 0;
  let stockTotal = 0;
  for (let i = 0; i < data.siteStates.length; i++) {
    const raw = data.siteStates[i];
    ensure(isPlainObject(raw), "bad site record");
    const id = validateInt(raw.id, "site id", 0, siteCount - 1);
    ensure(sites[id] === null, "duplicate site id");
    validateInt(raw.level, "site level", 0, data.levels - 1);
    const cap = validateInt(raw.cap, "site cap", 1);
    const stock = validateInt(raw.stock, "site stock", 0, cap);
    const last = validateInt(raw.lastRegenTick, "site regen tick", 0, data.tick);
    ensure(last === boundary, "site regen tick mismatch");
    sites[id] = { id: id, level: raw.level, cap: cap, stock: stock, lastRegenTick: last, neighbors: [] };
    capTotal += cap;
    stockTotal += stock;
  }
  for (let i = 0; i < siteCount; i++) ensure(sites[i] !== null, "missing site id");
  attachGraph(data.levels, siteCount, sites);
  ensure(data.initial === capTotal, "initial total mismatch");
  ensure(data.stock === stockTotal, "stock total mismatch");
  const members = new Array(memberCount);
  for (let i = 0; i < memberCount; i++) members[i] = null;
  let carryTotal = 0;
  const teamMembers = new Array(teamCount);
  for (let i = 0; i < teamCount; i++) teamMembers[i] = [];
  for (let i = 0; i < data.memberStates.length; i++) {
    const raw = data.memberStates[i];
    ensure(isPlainObject(raw), "bad member record");
    const id = validateInt(raw.id, "member id", 0, memberCount - 1);
    ensure(members[id] === null, "duplicate member id");
    const teamId = validateInt(raw.teamId, "member team", 0, teamCount - 1);
    ensure(raw.state === "active" || raw.state === "injured", "bad member state");
    const capacity = validateInt(raw.capacity, "member capacity", 1);
    const carry = validateInt(raw.carry, "member carry", 0, capacity);
    const recoverAt = validateInt(raw.recoverAt, "member recover tick", 0);
    if (raw.state === "active") ensure(recoverAt === 0, "active member recovery mismatch");
    else ensure(recoverAt > data.tick, "injured member recovery mismatch");
    members[id] = {
      id: id,
      teamId: teamId,
      state: raw.state,
      carry: carry,
      capacity: capacity,
      recoverAt: recoverAt
    };
    carryTotal += carry;
    teamMembers[teamId].push(id);
  }
  for (let i = 0; i < memberCount; i++) ensure(members[i] !== null, "missing member id");
  for (let i = 0; i < teamCount; i++) {
    teamMembers[i].sort(function (a, b) { return a - b; });
  }
  ensure(data.cargo === carryTotal, "cargo total mismatch");
  const teams = new Array(teamCount);
  for (let i = 0; i < teamCount; i++) teams[i] = null;
  const validStates = { idle: true, moving: true, harvesting: true, unloading: true, resting: true };
  for (let i = 0; i < data.teamStates.length; i++) {
    const raw = data.teamStates[i];
    ensure(isPlainObject(raw), "bad team record");
    const id = validateInt(raw.id, "team id", 0, teamCount - 1);
    ensure(teams[id] === null, "duplicate team id");
    ensure(typeof raw.state === "string" && validStates[raw.state] === true, "bad team state");
    const nextTick = validateInt(raw.nextTick, "team next tick", 0);
    ensure(nextTick > data.tick, "team next tick not future");
    let site = raw.site;
    let fromSite = raw.fromSite;
    let toSite = raw.toSite;
    if (raw.state === "moving") {
      ensure(site === -1, "moving team site mismatch");
      validateInt(fromSite, "team from site", 0, siteCount - 1);
      validateInt(toSite, "team to site", 0, siteCount - 1);
      ensure(sites[fromSite].neighbors.indexOf(toSite) !== -1, "moving team not on edge");
      const cost = edgeTicks(sites[fromSite], sites[toSite]);
      ensure(nextTick - data.tick >= 1 && nextTick - data.tick <= cost, "moving team schedule mismatch");
    } else {
      validateInt(site, "team site", 0, siteCount - 1);
      ensure(fromSite === site, "stationary team from mismatch");
      ensure(toSite === -1, "stationary team to mismatch");
      if (raw.state === "unloading") ensure(sites[site].level === 0, "unload outside entrance");
    }
    teams[id] = {
      id: id,
      site: site,
      fromSite: fromSite,
      toSite: toSite,
      state: raw.state,
      nextTick: nextTick,
      members: teamMembers[id]
    };
  }
  for (let i = 0; i < teamCount; i++) {
    ensure(teams[i] !== null, "missing team id");
    ensure(teams[i].members.length >= 1, "team without members");
  }
  const creatures = new Array(creatureCount);
  for (let i = 0; i < creatureCount; i++) creatures[i] = null;
  for (let i = 0; i < data.creatureStates.length; i++) {
    const raw = data.creatureStates[i];
    ensure(isPlainObject(raw), "bad creature record");
    const id = validateInt(raw.id, "creature id", 0, creatureCount - 1);
    ensure(creatures[id] === null, "duplicate creature id");
    const site = validateInt(raw.site, "creature site", 0, siteCount - 1);
    const nextTick = validateInt(raw.nextTick, "creature next tick", 0);
    ensure(nextTick > data.tick, "creature next tick not future");
    creatures[id] = { id: id, site: site, nextTick: nextTick };
  }
  for (let i = 0; i < creatureCount; i++) ensure(creatures[i] !== null, "missing creature id");
  ensure(data.initial + data.grown === data.stock + data.cargo + data.delivered, "mass mismatch");
  const world = {
    _sim: WORLD_TAG,
    method: method,
    seed: data.seed,
    levels: data.levels,
    tick: data.tick,
    sites: sites,
    teams: teams,
    members: members,
    creatures: creatures,
    initial: data.initial,
    grown: data.grown,
    stockTotal: data.stock,
    cargoTotal: data.cargo,
    delivered: data.delivered,
    moves: data.moves,
    heap: [],
    detailOpen: false,
    detailToken: null
  };
  if (method === "event") buildHeap(world);
  return world;
}

function checkDetailed(view) {
  ensure(view !== null && typeof view === "object", "bad detailed view");
  const world = view._world;
  ensure(world && world._sim === WORLD_TAG, "bad detailed world");
  ensure(world.detailOpen === true && world.detailToken === view._token, "detailed view is not active");
  return world;
}

function refreshDetailed(view) {
  const world = view._world;
  const siteId = view.siteId;
  const site = world.sites[siteId];
  syncSite(world, site, world.tick);
  view.tick = world.tick;
  view.day = Math.floor(world.tick / TICKS_PER_DAY);
  view.site = {
    id: site.id,
    level: site.level,
    cap: site.cap,
    stock: site.stock,
    lastRegenTick: site.lastRegenTick
  };
  view.teams = [];
  view.creatures = [];
  view.agenda = [];
  for (let ti = 0; ti < world.teams.length; ti++) {
    const team = world.teams[ti];
    if (team.site !== siteId) continue;
    syncTeamMembers(world, team, world.tick);
    const item = {
      id: team.id,
      site: team.site,
      state: team.state,
      nextTick: team.nextTick,
      cargo: 0,
      members: []
    };
    for (let k = 0; k < team.members.length; k++) {
      const member = world.members[team.members[k]];
      item.cargo += member.carry;
      item.members.push({
        id: member.id,
        teamId: member.teamId,
        state: member.state,
        carry: member.carry,
        capacity: member.capacity,
        recoverAt: member.recoverAt
      });
    }
    view.teams.push(item);
    view.agenda.push({ tick: team.nextTick, kind: "team", id: team.id });
  }
  for (let ci = 0; ci < world.creatures.length; ci++) {
    const creature = world.creatures[ci];
    if (creature.site !== siteId) continue;
    view.creatures.push({ id: creature.id, site: creature.site, nextTick: creature.nextTick });
    view.agenda.push({ tick: creature.nextTick, kind: "creature", id: creature.id });
  }
  view.agenda.sort(function (a, b) {
    if (a.tick !== b.tick) return a.tick - b.tick;
    const pa = a.kind === "team" ? 0 : 1;
    const pb = b.kind === "team" ? 0 : 1;
    if (pa !== pb) return pa - pb;
    return a.id - b.id;
  });
  return view;
}

export function openDetailed(world, siteId) {
  checkWorld(world);
  if (world.detailOpen) fail("detailed view already open");
  ensure(isInt(siteId) && siteId >= 0 && siteId < world.sites.length, "bad site id");
  const token = {};
  world.detailOpen = true;
  world.detailToken = token;
  const view = {
    _token: token,
    _world: world,
    siteId: siteId,
    tick: world.tick,
    day: Math.floor(world.tick / TICKS_PER_DAY),
    site: null,
    teams: [],
    creatures: [],
    agenda: []
  };
  refreshDetailed(view);
  return view;
}

export function detailSnapshot(view) {
  checkDetailed(view);
  refreshDetailed(view);
  const site = {
    id: view.site.id,
    level: view.site.level,
    cap: view.site.cap,
    stock: view.site.stock,
    lastRegenTick: view.site.lastRegenTick
  };
  const teams = [];
  for (let ti = 0; ti < view.teams.length; ti++) {
    const team = view.teams[ti];
    const members = [];
    for (let k = 0; k < team.members.length; k++) {
      const member = team.members[k];
      members.push({
        id: member.id,
        teamId: member.teamId,
        state: member.state,
        carry: member.carry,
        capacity: member.capacity,
        recoverAt: member.recoverAt
      });
    }
    teams.push({
      id: team.id,
      site: team.site,
      state: team.state,
      nextTick: team.nextTick,
      cargo: team.cargo,
      members: members
    });
  }
  const creatures = [];
  for (let ci = 0; ci < view.creatures.length; ci++) {
    const creature = view.creatures[ci];
    creatures.push({ id: creature.id, site: creature.site, nextTick: creature.nextTick });
  }
  const agenda = [];
  for (let ai = 0; ai < view.agenda.length; ai++) {
    const item = view.agenda[ai];
    agenda.push({ tick: item.tick, kind: item.kind, id: item.id });
  }
  return {
    siteId: view.siteId,
    tick: view.tick,
    day: view.day,
    site: site,
    teams: teams,
    creatures: creatures,
    agenda: agenda
  };
}

export function detailAdvance(view, ticks) {
  const world = checkDetailed(view);
  validateInt(ticks, "ticks", 0);
  if (ticks === 0) {
    refreshDetailed(view);
    return view;
  }
  const target = world.tick + ticks;
  ensure(Number.isSafeInteger(target), "time overflow");
  if (world.method === "tick") advanceTicksTick(world, target);
  else advanceTicksEvent(world, target);
  refreshDetailed(view);
  return view;
}

export function detailTakeCargo(view, teamId, memberId, amount) {
  const world = checkDetailed(view);
  validateInt(teamId, "team id", 0, world.teams.length - 1);
  validateInt(memberId, "member id", 0, world.members.length - 1);
  validateInt(amount, "amount", 1);
  const team = world.teams[teamId];
  const member = world.members[memberId];
  ensure(team.site === view.siteId, "team not in detailed site");
  ensure(member.teamId === teamId, "member not in team");
  syncTeamMembers(world, team, world.tick);
  ensure(member.state === "active", "member is not active");
  ensure(member.carry + amount <= member.capacity, "member capacity exceeded");
  const site = world.sites[view.siteId];
  syncSite(world, site, world.tick);
  ensure(site.stock >= amount, "site stock exceeded");
  member.carry += amount;
  site.stock -= amount;
  world.stockTotal -= amount;
  world.cargoTotal += amount;
  refreshDetailed(view);
  return amount;
}

export function closeDetailed(view) {
  const world = checkDetailed(view);
  world.detailOpen = false;
  world.detailToken = null;
  return world;
}

export { TICKS_PER_DAY };
