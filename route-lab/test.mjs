import { compile } from './solver.mjs';

function fail(message) {
  throw new Error(message);
}

function check(condition, message) {
  if (!condition) fail(message);
}

function close(a, b, tol) {
  const t = tol === undefined ? 1e-8 : tol;
  return Math.abs(a - b) <= t * Math.max(1, Math.abs(a), Math.abs(b));
}

function person(extra) {
  const p = { width: 0.6, height: 1.8, up: 2, down: 2, wade: 0, rope: false, speed: 1 };
  if (extra) {
    for (const key in extra) p[key] = extra[key];
  }
  return p;
}

function edge(u, v, kind, width, headroom, depth, known) {
  return [u, v, kind, width, headroom, depth === undefined ? 0 : depth, known === undefined ? true : known];
}

function ask(start, goal, party) {
  return { start, goal, party };
}

function askObjective(start, goal, party, objective) {
  return { start, goal, party, objective };
}

export function selfTest() {
  const passed = [];

  {
    const solver = compile({ nodes: [[0, 0, 0]], edges: [] });
    const r = solver.plan(ask(0, 0, [person()]));
    check(r !== null, 'empty result');
    check(r.edges.length === 0 && r.steps.length === 0, 'empty arrays');
    check(r.cost === 0 && r.finish === 0 && r.regroup.length === 0, 'empty zeros');
    passed.push('empty-start-goal');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [3, 4, 0]],
      edges: [edge(0, 1, 'walk', 4, 3)]
    });
    const r = solver.plan(ask(0, 1, [person({ speed: 2 }), person({ speed: 4 })]));
    check(r !== null && r.edges.length === 1 && r.edges[0] === 0, 'straight path');
    check(close(r.cost, 4.9), 'straight cost');
    check(r.steps[0].mode === 'open', 'straight mode');
    check(r.steps[0].slots.length === 2, 'straight slots count');
    check(close(r.steps[0].slots[0][0], 0) && close(r.steps[0].slots[0][1], 4.9), 'straight first slot');
    check(close(r.steps[0].slots[1][0], 0) && close(r.steps[0].slots[1][1], 4.9), 'straight second slot');
    check(close(r.finish, 4.9) && r.regroup.length === 0, 'straight finish');
    passed.push('straight-walk-cost');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [1, 1, 0]],
      edges: [
        edge(0, 1, 'walk', 4, 3),
        edge(1, 0, 'walk', 4, 3)
      ]
    });
    const up = solver.plan(ask(0, 1, [person({ up: 1, down: 0.4, speed: 1 })]));
    check(up !== null && up.edges.length === 1 && up.edges[0] === 0, 'up direction');
    check(close(up.cost, Math.SQRT2 + 0.6), 'up cost');
    const upFail = solver.plan(ask(0, 1, [person({ up: 0.4, down: 1, speed: 1 })]));
    check(upFail === null, 'up limit rejects');
    const down = solver.plan(ask(1, 0, [person({ up: 0.4, down: 1, speed: 1 })]));
    check(down !== null && down.edges.length === 1 && down.edges[0] === 1, 'down direction');
    check(close(down.cost, Math.SQRT2), 'down cost');
    const downFail = solver.plan(ask(1, 0, [person({ up: 1, down: 0.4, speed: 1 })]));
    check(downFail === null, 'down limit rejects');
    const upTol = solver.plan(ask(0, 1, [person({ up: 0.9999999995, down: 0.5, speed: 1 })]));
    check(upTol !== null && upTol.edges[0] === 0, 'slope tolerance');
    passed.push('slope-directed');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [2, 0, 0], [5, 0, 0]],
      edges: [
        edge(0, 1, 'walk', 1.0000000005, 2.0000000005),
        edge(1, 2, 'walk', 3, 3)
      ]
    });
    const tight = person({ width: 1, height: 2, speed: 1 });
    const r = solver.plan(ask(0, 2, [tight]));
    check(r !== null && r.edges.length === 2 && r.edges[0] === 0 && r.edges[1] === 1, 'bounds path');
    check(close(r.cost, 5), 'bounds cost');
    check(r.steps[0].mode === 'line' && r.steps[1].mode === 'open', 'width three threshold');
    check(r.regroup.length === 1 && r.regroup[0] === 1, 'bounds regroup');
    const tooWide = solver.plan(ask(0, 1, [person({ width: 1.000000002, height: 2, speed: 1 })]));
    check(tooWide === null, 'width rejects');
    const tooTall = solver.plan(ask(0, 1, [person({ width: 1, height: 2.000000002, speed: 1 })]));
    check(tooTall === null, 'headroom rejects');
    const exact = solver.plan(ask(0, 1, [person({ width: 1.0000000005, height: 2.0000000005, speed: 1 })]));
    check(exact !== null && exact.edges[0] === 0, 'bounds equality');
    passed.push('bounds-tolerance');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [2, 0, 0], [4, 0, 0], [6, 0, 0]],
      edges: [
        edge(0, 1, 'walk', 4, 3, 0, false),
        edge(0, 2, 'pit', 4, 3, 0, true),
        edge(0, 3, 'ramp', 4, 3, 0, true)
      ]
    });
    check(solver.plan(ask(0, 1, [person()])) === null, 'unknown rejects');
    check(solver.plan(ask(0, 2, [person()])) === null, 'pit rejects');
    check(solver.plan(ask(0, 3, [person()])) === null, 'bad kind rejects');
    passed.push('unknown-pit-blocked');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [2, 0, 0], [2, 1, 0], [2, 4, 0], [7, 4, 0]],
      edges: [
        edge(0, 1, 'walk', 2, 3),
        edge(1, 2, 'stairs', 1.5, 3),
        edge(2, 3, 'rope', 1, 4),
        edge(3, 4, 'walk', 10, 5),
        edge(4, 3, 'walk', 10, 5),
        edge(3, 2, 'rope', 1, 4),
        edge(2, 1, 'stairs', 1.5, 3),
        edge(1, 0, 'walk', 2, 3)
      ]
    });
    const party = [
      person({ width: 0.6, height: 1.7, rope: true }),
      person({ width: 0.6, height: 1.7, rope: true }),
      person({ width: 0.6, height: 1.7, rope: true })
    ];
    const forward = solver.plan(ask(0, 4, party));
    check(forward !== null, 'gap forward result');
    check(forward.edges.length === 4, 'gap forward length');
    check(forward.edges[0] === 0 && forward.edges[1] === 1 && forward.edges[2] === 2 && forward.edges[3] === 3, 'gap forward order');
    check(close(forward.cost, 20), 'gap forward cost');
    check(forward.steps[0].mode === 'line' && forward.steps[1].mode === 'line', 'gap line modes');
    check(forward.steps[2].mode === 'line' && forward.steps[3].mode === 'open', 'gap hall mode');
    check(forward.regroup.length === 1 && forward.regroup[0] === 3, 'gap regroup');
    check(close(forward.finish, 41.6), 'gap finish');
    const back = solver.plan(ask(4, 0, party));
    check(back !== null, 'gap back result');
    check(back.edges.length === 4, 'gap back length');
    check(back.edges[0] === 4 && back.edges[1] === 5 && back.edges[2] === 6 && back.edges[3] === 7, 'gap back order');
    check(close(back.cost, 17.6), 'gap back cost');
    check(back.steps[0].mode === 'open' && back.steps[1].mode === 'line', 'gap back modes');
    check(back.steps[2].mode === 'line' && back.steps[3].mode === 'line', 'gap back tail modes');
    check(back.regroup.length === 0, 'gap back regroup');
    passed.push('gap-stairs-rope-hall');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [0.2, 0, 0], [0.3, 0, 0]],
      edges: [
        edge(0, 1, 'stairs', 1.5, 3),
        edge(1, 2, 'rope', 1, 3)
      ]
    });
    const party = [person({ rope: true }), person({ rope: true })];
    const r = solver.plan(ask(0, 2, party));
    check(r !== null && r.edges.length === 2, 'short stair rope path');
    check(r.steps[0].mode === 'line' && r.steps[1].mode === 'line', 'short stair rope modes');
    check(close(r.steps[0].slots[0][0], 0) && close(r.steps[0].slots[0][1], 0.32), 'short stairs first');
    check(close(r.steps[0].slots[1][0], 0.32) && close(r.steps[0].slots[1][1], 0.64), 'short stairs second');
    check(close(r.steps[1].slots[0][0], 0.32) && close(r.steps[1].slots[0][1], 0.62), 'short rope first');
    check(close(r.steps[1].slots[1][0], 0.64) && close(r.steps[1].slots[1][1], 0.94), 'short rope second');
    check(close(r.finish, 0.94) && r.regroup.length === 0, 'short rope finish');
    passed.push('short-stairs-rope');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [1, 0, 0], [3, 0, 0], [6, 0, 0]],
      edges: [
        edge(0, 1, 'walk', 2, 3),
        edge(1, 2, 'walk', 4, 3),
        edge(2, 3, 'walk', 5, 3)
      ]
    });
    const r = solver.plan(ask(0, 3, [person(), person()]));
    check(r !== null && r.edges.length === 3, 'line open path');
    check(r.steps[0].mode === 'line' && r.steps[1].mode === 'open' && r.steps[2].mode === 'open', 'line open modes');
    check(close(r.steps[0].slots[0][0], 0) && close(r.steps[0].slots[1][0], 1), 'line spacing');
    check(close(r.steps[1].slots[0][0], 1) && close(r.steps[1].slots[1][0], 2), 'open overlap');
    check(close(r.steps[2].slots[0][0], 3) && close(r.steps[2].slots[1][0], 4), 'second open entries');
    check(close(r.finish, 7), 'line open finish');
    check(r.regroup.length === 1 && r.regroup[0] === 1, 'line open regroup');
    passed.push('line-open-regroup');

    const solver2 = compile({
      nodes: [[0, 0, 0], [1, 0, 0], [2, 0, 0], [3, 0, 0]],
      edges: [
        edge(0, 1, 'walk', 4, 3),
        edge(1, 2, 'walk', 2, 3),
        edge(2, 3, 'walk', 4, 3)
      ]
    });
    const r2 = solver2.plan(ask(0, 3, [person()]));
    check(r2 !== null && r2.steps[0].mode === 'open' && r2.steps[1].mode === 'line' && r2.steps[2].mode === 'open', 'open line open modes');
    check(r2.regroup.length === 1 && r2.regroup[0] === 2, 'regroup later open');
    check(close(r2.finish, 3), 'regroup line finish');
    passed.push('regroup-after-open');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [2, 0, 0], [4, 0, 0], [0, 0, 3], [4, 0, 3]],
      edges: [
        edge(0, 1, 'water', 4, 3, 0.5),
        edge(1, 2, 'walk', 4, 3),
        edge(0, 3, 'walk', 4, 3),
        edge(3, 4, 'walk', 4, 3),
        edge(4, 2, 'walk', 4, 3)
      ]
    });
    const wet = solver.plan(ask(0, 2, [person({ wade: 0.5, width: 1 })]));
    check(wet !== null && wet.edges.length === 2 && wet.edges[0] === 0 && wet.edges[1] === 1, 'water direct');
    check(close(wet.cost, 5), 'water direct cost');
    check(wet.steps[0].mode === 'open' && wet.steps[1].mode === 'open', 'water modes');
    const wetTol = solver.plan(ask(0, 2, [person({ wade: 0.4999999995, width: 1 })]));
    check(wetTol !== null && wetTol.edges[0] === 0, 'water wade tolerance');
    const dry = solver.plan(ask(0, 2, [person({ wade: 0.4, width: 1 })]));
    check(dry !== null && dry.edges.length === 3, 'water bypass length');
    check(dry.edges[0] === 2 && dry.edges[1] === 3 && dry.edges[2] === 4, 'water bypass order');
    check(close(dry.cost, 10), 'water bypass cost');
    passed.push('water-wade-bypass');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [4, 0, 0], [0, 0, 1]],
      edges: [
        edge(0, 1, 'stairs', 4, 3),
        edge(0, 2, 'walk', 4, 3),
        edge(2, 1, 'walk', 4, 3)
      ]
    });
    const r = solver.plan(ask(0, 1, [person()]));
    check(r !== null && r.edges.length === 2, 'detour length');
    check(r.edges[0] === 1 && r.edges[1] === 2, 'detour chooses walk');
    check(close(r.cost, 1 + Math.sqrt(17)), 'detour cost');
    passed.push('detour-stairs-walk');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [3, 0, 0], [0, 0, 2], [3, 0, 2]],
      edges: [
        edge(0, 1, 'walk', 1.2, 3),
        edge(0, 2, 'walk', 4, 3),
        edge(2, 3, 'walk', 4, 3),
        edge(3, 1, 'walk', 4, 3)
      ]
    });
    const narrow = solver.plan(ask(0, 1, [person({ width: 1, height: 2 })]));
    check(narrow !== null && narrow.edges.length === 1 && narrow.edges[0] === 0, 'narrow route');
    check(close(narrow.cost, 3) && narrow.steps[0].mode === 'line', 'narrow cost mode');
    const wide = solver.plan(ask(0, 1, [person({ width: 2, height: 2 })]));
    check(wide !== null && wide.edges.length === 3, 'wide route length');
    check(wide.edges[0] === 1 && wide.edges[1] === 2 && wide.edges[2] === 3, 'wide route order');
    check(close(wide.cost, 7), 'wide route cost');
    const pair = solver.plan(ask(0, 1, [person({ width: 1, height: 2, speed: 2 }), person({ width: 1, height: 2, speed: 4 })]));
    check(pair !== null && pair.edges.length === 1 && pair.edges[0] === 0, 'pair route');
    check(close(pair.cost, 1.5), 'pair slowest cost');
    check(close(pair.steps[0].slots[0][1], 1.5) && close(pair.steps[0].slots[1][1], 2.5), 'pair line slots');
    check(close(pair.finish, 2.5), 'pair finish');
    passed.push('profiles-differ');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [0, 1, 0], [5, 0, 0]],
      edges: [
        edge(0, 1, 'rope', 1.5, 3),
        edge(0, 2, 'walk', 4, 3),
        edge(2, 1, 'walk', 4, 3)
      ]
    });
    const ropeParty = [person({ width: 0.5, height: 1.7, up: 1, down: 2, rope: true })];
    const rope = solver.plan(ask(0, 1, ropeParty));
    check(rope !== null && rope.edges.length === 1 && rope.edges[0] === 0, 'rope direct');
    check(close(rope.cost, 3.6) && rope.steps[0].mode === 'line', 'rope cost mode');
    const mixed = [person({ width: 0.5, height: 1.7, up: 1, down: 2, rope: true }), person({ width: 0.5, height: 1.7, up: 1, down: 2, rope: false })];
    const walk = solver.plan(ask(0, 1, mixed));
    check(walk !== null && walk.edges.length === 2, 'rope all length');
    check(walk.edges[0] === 1 && walk.edges[1] === 2, 'rope all route');
    check(close(walk.cost, 5.6 + Math.sqrt(26)), 'rope all cost');
    passed.push('rope-all-required');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [0.2, 3, 0], [1, 0, 0]],
      edges: [
        edge(0, 1, 'stairs', 2, 3),
        edge(0, 2, 'walk', 4, 1.5)
      ]
    });
    const p = person({ up: 1, down: 1, width: 0.6, height: 1.8 });
    const stairs = solver.plan(ask(0, 1, [p]));
    check(stairs !== null && stairs.edges.length === 1 && stairs.edges[0] === 0, 'stairs ignores slope');
    check(stairs.steps[0].mode === 'line', 'stairs mode');
    check(close(stairs.cost, Math.sqrt(9.04) * 1.6 + 1.8), 'stairs cost');
    const low = solver.plan(ask(0, 2, [p]));
    check(low === null, 'low ceiling rejects');
    passed.push('stairs-no-slope-headroom');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [1, 0, 0], [2, 0, 0], [5, 0, 0]],
      edges: [
        edge(0, 1, 'walk', 4, 3),
        edge(1, 2, 'walk', 4, 3)
      ]
    });
    const forward = solver.plan(ask(0, 2, [person()]));
    check(forward !== null && forward.edges.length === 2 && forward.edges[0] === 0 && forward.edges[1] === 1, 'directed forward');
    check(close(forward.cost, 2), 'directed forward cost');
    check(solver.plan(ask(2, 0, [person()])) === null, 'directed reverse absent');
    check(solver.plan(ask(1, 0, [person()])) === null, 'directed middle reverse absent');
    check(solver.plan(ask(0, 3, [person()])) === null, 'directed isolated absent');
    passed.push('broken-direction');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [4, 0, 0]],
      edges: [
        edge(0, 1, 'walk', 1.2, 3),
        edge(0, 1, 'stairs', 4, 3),
        edge(1, 0, 'walk', 4, 3)
      ]
    });
    const narrow = solver.plan(ask(0, 1, [person({ width: 1 })]));
    check(narrow !== null && narrow.edges.length === 1 && narrow.edges[0] === 0, 'parallel narrow');
    check(close(narrow.cost, 4) && narrow.steps[0].mode === 'line', 'parallel narrow cost');
    const wide = solver.plan(ask(0, 1, [person({ width: 2 })]));
    check(wide !== null && wide.edges.length === 1 && wide.edges[0] === 1, 'parallel wide');
    check(close(wide.cost, 6.4) && wide.steps[0].mode === 'line', 'parallel wide cost');
    const back = solver.plan(ask(1, 0, [person({ width: 2 })]));
    check(back !== null && back.edges.length === 1 && back.edges[0] === 2, 'parallel reverse');
    check(close(back.cost, 4) && back.steps[0].mode === 'open', 'parallel reverse cost');
    passed.push('parallel-arcs');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [1, 0, 0], [2, 0, 0]],
      edges: [
        edge(0, 1, 'walk', 2, 3),
        edge(1, 2, 'walk', 4, 3)
      ]
    });
    const p = person();
    const first = solver.plan(ask(0, 2, [p]));
    check(first !== null && first.edges.length === 2, 'cache first length');
    check(first.edges[0] === 0 && first.edges[1] === 1, 'cache first order');
    check(close(first.cost, 2) && close(first.finish, 2), 'cache first values');
    check(first.regroup.length === 1 && first.regroup[0] === 1, 'cache first regroup');
    first.edges[0] = 99;
    first.cost = 99;
    first.steps[0].slots[0][0] = 99;
    first.steps[0].slots[0][1] = 99;
    first.regroup[0] = 99;
    const second = solver.plan(ask(0, 2, [p]));
    check(second !== null && second.edges[0] === 0 && second.edges[1] === 1, 'cache second order');
    check(close(second.cost, 2) && close(second.finish, 2), 'cache second values');
    check(close(second.steps[0].slots[0][0], 0) && close(second.steps[0].slots[0][1], 1), 'cache second slots');
    check(second.regroup.length === 1 && second.regroup[0] === 1, 'cache second regroup');
    check(solver.plan(ask(2, 0, [p])) === null, 'cache null first');
    check(solver.plan(ask(2, 0, [p])) === null, 'cache null second');
    passed.push('cache-reuse');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [0, 1, 0], [4, 0, 0]],
      edges: [
        edge(0, 1, 'rope', 1.5, 3),
        edge(0, 2, 'walk', 4, 3),
        edge(2, 1, 'walk', 4, 3)
      ]
    });
    const party = [
      person({ width: 0.6, height: 1.7, rope: true }),
      person({ width: 0.6, height: 1.7, rope: true }),
      person({ width: 0.6, height: 1.7, rope: true })
    ];
    const costDefault = solver.plan(ask(0, 1, party));
    check(costDefault !== null && costDefault.edges.length === 1 && costDefault.edges[0] === 0, 'finish rope cost default');
    check(close(costDefault.cost, 3.6), 'finish rope cost default value');
    const costExplicit = solver.plan(askObjective(0, 1, party, 'cost'));
    check(costExplicit !== null && costExplicit.edges.length === 1 && costExplicit.edges[0] === 0, 'finish rope cost explicit');
    check(close(costExplicit.cost, 3.6) && close(costExplicit.finish, 10.8), 'finish rope cost explicit values');
    const byFinish = solver.plan(askObjective(0, 1, party, 'finish'));
    check(byFinish !== null && byFinish.edges.length === 2, 'finish rope party length');
    check(byFinish.edges[0] === 1 && byFinish.edges[1] === 2, 'finish rope party detour');
    check(close(byFinish.cost, 4.6 + Math.sqrt(17)), 'finish rope party cost');
    check(close(byFinish.finish, 4.6 + Math.sqrt(17)), 'finish rope party finish');
    check(byFinish.steps[0].mode === 'open' && byFinish.steps[1].mode === 'open', 'finish rope party modes');
    check(byFinish.regroup.length === 0, 'finish rope party regroup');
    passed.push('finish-rope-party-bypass');

    const single = [person({ width: 0.6, height: 1.7, rope: true })];
    const singleFinish = solver.plan(askObjective(0, 1, single, 'finish'));
    check(singleFinish !== null && singleFinish.edges.length === 1 && singleFinish.edges[0] === 0, 'finish rope singleton route');
    check(close(singleFinish.cost, 3.6) && close(singleFinish.finish, 3.6), 'finish rope singleton values');
    passed.push('finish-singleton-rope');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [2, 0, 0], [2, 1, 0], [2, 4, 0], [7, 4, 0], [9, 4, 0], [9, 5, 0], [9, 8, 0]],
      edges: [
        edge(0, 1, 'walk', 2, 3),
        edge(1, 2, 'stairs', 1.5, 3),
        edge(2, 3, 'rope', 1, 4),
        edge(3, 4, 'walk', 10, 5),
        edge(4, 5, 'walk', 2, 3),
        edge(5, 6, 'stairs', 1.5, 3),
        edge(6, 7, 'rope', 1, 4)
      ]
    });
    const party = [
      person({ width: 0.6, height: 1.7, rope: true }),
      person({ width: 0.6, height: 1.7, rope: true }),
      person({ width: 0.6, height: 1.7, rope: true })
    ];
    const r = solver.plan(askObjective(0, 7, party, 'finish'));
    check(r !== null && r.edges.length === 7, 'finish sections length');
    check(r.edges[0] === 0 && r.edges[1] === 1 && r.edges[2] === 2 && r.edges[3] === 3, 'finish sections first half');
    check(r.edges[4] === 4 && r.edges[5] === 5 && r.edges[6] === 6, 'finish sections second half');
    check(close(r.cost, 35), 'finish sections cost');
    check(close(r.finish, 56.6), 'finish sections finish');
    check(r.steps[0].mode === 'line' && r.steps[1].mode === 'line' && r.steps[2].mode === 'line', 'finish sections first modes');
    check(r.steps[3].mode === 'open' && r.steps[4].mode === 'line' && r.steps[5].mode === 'line' && r.steps[6].mode === 'line', 'finish sections second modes');
    check(r.regroup.length === 1 && r.regroup[0] === 3, 'finish sections regroup');
    passed.push('finish-multiple-sections');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [2, 0, 0], [0, 0, 2.5], [2, 4, 0]],
      edges: [
        edge(0, 1, 'stairs', 4, 3),
        edge(0, 2, 'walk', 4, 3),
        edge(2, 1, 'walk', 4, 3),
        edge(1, 3, 'stairs', 4, 3)
      ]
    });
    const party = [person(), person(), person()];
    const near = solver.plan(askObjective(0, 1, party, 'finish'));
    check(near !== null && near.edges.length === 2, 'finish labels near length');
    check(near.edges[0] === 1 && near.edges[1] === 2, 'finish labels near detour');
    check(close(near.cost, 2.5 + Math.sqrt(10.25)), 'finish labels near cost');
    check(close(near.finish, 2.5 + Math.sqrt(10.25)), 'finish labels near finish');
    const far = solver.plan(askObjective(0, 3, party, 'finish'));
    check(far !== null && far.edges.length === 2, 'finish labels far length');
    check(far.edges[0] === 0 && far.edges[1] === 3, 'finish labels far stairs');
    check(close(far.cost, 12), 'finish labels far cost');
    check(close(far.finish, 29.6), 'finish labels far finish');
    passed.push('finish-two-labels');
  }

  {
    const solver = compile({
      nodes: [[0, 0, 0], [0.2, 0, 0], [0.3, 0, 0]],
      edges: [
        edge(0, 1, 'stairs', 1.5, 3),
        edge(1, 2, 'rope', 1, 3)
      ]
    });
    const party = [person({ rope: true }), person({ rope: true })];
    const r = solver.plan(askObjective(0, 2, party, 'finish'));
    check(r !== null && r.edges.length === 2 && r.edges[0] === 0 && r.edges[1] === 1, 'finish mixed path');
    check(close(r.cost, 0.62), 'finish mixed cost');
    check(close(r.finish, 0.94), 'finish mixed finish');
    check(close(r.steps[0].slots[0][1], 0.32) && close(r.steps[0].slots[1][0], 0.32), 'finish mixed stairs slots');
    check(close(r.steps[1].slots[0][0], 0.32) && close(r.steps[1].slots[1][0], 0.64), 'finish mixed rope slots');
    check(r.steps[0].mode === 'line' && r.steps[1].mode === 'line', 'finish mixed modes');
    passed.push('finish-mixed-line-slots');
  }

  check(passed.length >= 12, 'too few checks');
  if (new Set(passed).size !== passed.length) fail('duplicate check names');
  return passed;
}
