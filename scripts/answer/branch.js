// The imagined permission and finish come from the supplied model, even if
// its predictions contradict each other. A physical disagreement is displayed
// separately. Stopping is different from receiving a reading of zero.
function stepOn(q, h, first, action) {
  requireValid(range(action, 1, 115));
  const probe = action > 112;
  let high = 0, low = 0, floor = 0, reading = 0;
  if (!first || first > 112) {
    if (!probe) {
      const t = firstRecord(q, h, action);
      high = t[0]; low = t[1];
      floor = t[10 + slotOf(action)];
      reading = t[3 + slotOf(action)];
    }
  } else if (probe) {
    const t = firstRecord(q, h, first);
    high = t[0]; low = t[1]; reading = t[action - 113];
  } else {
    [high, low, floor, reading] = lastRecord(q, h, first, action);
  }
  const cap = probe ? null : q.caps[(h > 4 ? 7 : 0) + slotOf(action)];
  return { h, high, low, floor: probe ? null : floor, reading, cap,
    allowed: probe || floor <= cap, passes: high >= q.needs[0] && low >= q.needs[1] };
}
function asMask(hypotheses) {
  return hypotheses.reduce((mask, s) => mask | bit(s.h), 0);
}
// Status order is defined at the point where each path ends. A row is
// hypothetical until the prior has accepted the common proposed action.
function named(q, prior, h, opening, following) {
  requireValid(masks.includes(prior) && range(h, 1, 8) &&
    range(opening, 0, 115) && range(following, 0, 115));
  const path = { h, prior, opening, following, first: [], second: [], blocked: [],
    group: null, final: null, declared: false };
  if (!(prior & bit(h))) return { ...path, status: 0 };
  if (!opening) return { ...path, status: 5 };
  path.first = members(prior).map(p => stepOn(q, p, 0, opening));
  path.blocked = path.first.filter(r => !r.allowed).map(r => r.h);
  if (path.blocked.length) return { ...path, status: 1 };
  path.one = path.first.find(r => r.h === h);
  const next = path.first.filter(r => r.reading === path.one.reading);
  path.group = asMask(next);
  if (next.every(r => r.passes)) return { ...path, status: 2, declared: true, final: path.group };
  if (!following) return { ...path, status: 6, final: path.group };
  path.second = next.map(r => stepOn(q, r.h, opening, following));
  path.blocked = path.second.filter(r => !r.allowed).map(r => r.h);
  if (path.blocked.length) return { ...path, status: 3 };
  path.two = path.second.find(r => r.h === h);
  const last = path.second.filter(r => r.reading === path.two.reading);
  return { ...path, status: 4, final: asMask(last), declared: last.every(r => r.passes) };
}

// Rejoin each selected path. Code 0 can mean a missing slot, an earned
// finish, or a voluntary stop. Rows outside the prior are always absent.
function verifyWinner(q, prior, row) {
  const [count, first, ...next] = row;
  requireValid(row.length === 10 && first <= 115 && next.every(x => x <= 115) && !!count === !!first);
  let earned = 0;
  const paths = [];
  for (const h of bodies) {
    const action = next[h - 1];
    if (!(prior & bit(h))) { requireValid(!action); continue; }
    const p = paths[h] = named(q, prior, h, first, action);
    requireValid([2, 4, 5, 6].includes(p.status));
    if (p.status === 2 || p.status === 5) requireValid(!action);
    if (p.group) requireValid(members(p.group).every(m => next[m - 1] === action));
    earned += Number(p.declared);
  }
  for (const p of paths.filter(Boolean)) {
    if (p.following) requireValid(members(p.group).some(h => paths[h].declared));
  }
  requireValid(earned === count);
  return { row, count, first, next, paths };
}

function firstFields(job, areas, stock) {
  const points = [...job.targets, 106, ...job.paths.map(p => p[1])];
  return [...points.map(i => stock[i]), ...areas.map(disc => Math.min(...disc.map(i => stock[i])))];
}
function examine(job, q, reference, h, first, last) {
  const t = firstRecord(q, h, first), u = lastRecord(q, h, first, last);
  const j = slotOf(first), k = slotOf(last), areas = job.areas[Number(h > 4)];
  const before = applyPhysical(fresh, h, ...job.paths[j], depthOf(first));
  const after = applyPhysical(before.stock, h, ...job.paths[k], depthOf(last));
  const trueT = firstFields(job, areas, before.stock);
  const trueU = [...Array.from(job.targets, i => after.stock[i]), after.level, after.reply];
  requireValid(sameBytes(firstRecord(reference, h, first), trueT) &&
    sameBytes(lastRecord(reference, h, first, last), trueU));
  const imagined = new Uint8Array(225);
  for (const i of areas[j]) imagined[i] = t[10 + j];
  const implied = firstFields(job, areas, imagined);
  const markers = Array.from(job.targets, (i, p) =>
    u[p] === (areas[k].includes(i) ? Math.max(t[p], u[2]) : t[p]));
  return {
    t, u, trueT, trueU, implied, before, after, sameT: sameBytes(t, trueT), sameU: sameBytes(u, trueU),
    coherent: sameBytes(t, implied), markers,
    withinFirst: t[10 + j] <= depthOf(first),
    withinLast: u[2] <= Math.max(t[10 + k], depthOf(last)), minimum: u[2] >= t[10 + k],
    endpoint: u[3] === Math.max(t[3 + k], u[2]), old: t[10 + k], sample: t[3 + k],
  };
}

// A permissible stop may have arrived in place of a more useful answer.
// Compare the submitted winner to every alternative, respecting the first
// maximum in action order. Reuse a continuation only in the same opening.
const population = Array.from({ length: 256 }, (_, m) => members(m));
function checkOptima(q, winners) {
  const openingGroups = new Uint8Array(17), prepared = new Uint8Array(256);
  const values = new Uint8Array(256), choices = new Uint8Array(256);
  const groups = new Uint8Array(8), readings = new Uint8Array(8);
  for (let first = 1; first <= 115; first++) {
    openingGroups.fill(0);
    prepared.fill(0);
    let allowed = 0, finished = 0;
    for (const h of bodies) {
      const row = stepOn(q, h, 0, first);
      if (row.allowed) allowed |= bit(h);
      if (row.passes) finished |= bit(h);
      openingGroups[row.reading] |= bit(h);
    }
    for (const h of bodies) {
      if (allowed & bit(h)) groups[h - 1] = openingGroups.find(m => m & bit(h));
    }
    for (const [m, plan] of winners) {
      if ((m & allowed) !== m) continue;
      if (first > plan.first && plan.count === population[m].length) continue;
      let total = 0;
      for (const h of population[m]) {
        const g = m & groups[h - 1], set = population[g];
        if (set[0] !== h) continue;
        if (!prepared[g]) {
          prepared[g] = 1;
          let best = (g & finished) === g ? set.length : 0, selected = 0;
          actions: for (let action = 1; best < set.length && action <= 115; action++) {
            let misses = 0;
            for (const p of set) {
              const x = stepOn(q, p, first, action);
              if (!x.allowed) continue actions;
              readings[p - 1] = x.reading;
              if (!x.passes) misses |= 1 << x.reading;
            }
            let count = 0;
            for (const p of set) count += Number(!(misses & (1 << readings[p - 1])));
            if (count > best) { best = count; selected = action; }
          }
          values[g] = best;
          choices[g] = selected;
        }
        total += values[g];
        if (plan.first === first) requireValid(plan.next[h - 1] === choices[g]);
      }
      requireValid(total < plan.count || (total === plan.count && first >= plan.first));
      if (first === plan.first) requireValid(total === plan.count);
    }
  }
}
