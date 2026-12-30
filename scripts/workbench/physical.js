// The observer's timeline is independent of the fully evaluated alternatives.
const $ = (id) => document.getElementById(id);
const show = (id, text) => {
  $(id).textContent = text;
};
const bit = (h) => 1 << (h - 1);
const bodies = [1, 2, 3, 4, 5, 6, 7, 8];
const active = [0, 1, 2, 4, 5, 6, 7];
const policies = [...active, 8]; // 8 is the privileged comparator. Never transmitted.
const masks = [1, 2, 4, 6, 8, 12, 16, 17, 32, 34, 64, 68, 96, 102, 128, 136, 192, 196, 204, 238, 255];
const coord = (i) => `(${i % 25}, ${Math.floor(i / 25)})`;
const bits = (k) => k === 8 ? "Full" : k.toString(2).padStart(3, "0");
const members = (mask) => bodies.filter((h) => mask & bit(h));
const unique = (seq) => [...new Set(seq)].sort((a, b) => a - b);
const range = (x, lo, hi) => Number.isSafeInteger(x) && x >= lo && x <= hi;
const firstJob = (a) =>
  range(a, 7001, 7096) || (range(a, 3921, 5072) && Math.floor((a - 2001) / 192) % 2 === 0);
const secondJob = (b) => range(b, 3921, 5072) || range(b, 6001, 6024);
const requireValid = (condition) => {
  if (!condition) throw Error("Invalid experiment or incomplete solver response.");
};

const fresh = new Uint8Array(225);

// The evaluator knows the commands for the seven price offers on each A.
// A plan is selected without access to B or the actual member.
const originalCommands = new DataView(Uint8Array.from(atob("@FIRST@"), c => c.charCodeAt(0)).buffer);
const sameBytes = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);
function verifyPrice(a, k, tree) {
  const offset = a >= 7001 ? 576 + a - 7001 : 192 * Math.floor((a - 3921) / 384) + (a - 3921) % 192;
  const start = 70 * offset + 10 * active.indexOf(k);
  matchCommands(originalCommands, start, tree);
}
function matchCommands(commands, start, tree) {
  for (let i = 0; i < 5; i++) {
    const code = i ? (tree.branches[i - 1]?.[2] ?? 0) : tree.first;
    requireValid(commands.getUint16(start + i * 2, true) === code);
  }
}

// Reconstruct the public old and lowered drawings by their generating rules.
// A drawing supplied in full on operation 5 is never inferred from its label.
function standard(id) {
  const lowered = range(id, 7001, 7096), uniform = range(id, 6001, 6024);
  requireValid(lowered || secondJob(id));
  const size = lowered ? 32 : uniform ? 8 : 384;
  const index = id - (lowered ? 7001 : uniform ? 6001 : 3921);
  const family = Math.floor(index / size), v = index % size;
  const target = uniform ? 15 + v % 2 : [3, 5, 7, 10, 12, 14][(v >> 5) % 6];
  const mark = uniform ? v >> 1 : (v >> 3) & 3;
  const delta = uniform ? 0 : (v >> 2) & 1;
  const two = uniform || v >= 192;
  const circles = [0, 1, -25, ...[[-26], [-1, -24], [-1, 25]][family]];
  const ends = [[-50, 50], [-1, 26], [-2, 2], [-50, -2, 26]];
  const g = new Uint8Array(450);
  function paint(c, value) {
    for (let x = -2; x <= 2; x++) {
      const r = 2 - Math.abs(x);
      for (let y = -r; y <= r; y++) g[2 * (c + x + 25 * y) + 1] = value;
    }
  }
  function patch(c, needs, demand, edge) {
    for (const i of circles) paint(c + i, demand + Number(!uniform));
    for (const i of needs) g[2 * (c + i)] = demand;
    if (uniform) return;
    g[2 * (c + ((v & edge) ? 3 : 0)) + 1] = demand;
    if (!two) g[2 * (c + (v % 2 ? 51 : -24)) + 1] = demand - delta;
  }
  paint(104, lowered ? 4 : 7);
  patch(112, ends[two ? mark >> 1 : mark], target, 2);
  if (two) patch(120, mark % 2 ? [1] : ends[0], target - delta, 1);
  return g;
}

const centers = Array.from({ length: 105 }, (_, i) => 52 + i % 21 + 25 * Math.floor(i / 21));
const segments = centers.flatMap(a => centers.filter(b =>
  (a <= b && b - a <= 4 && Math.floor(a / 25) === Math.floor(b / 25)) ||
  (a < b && b - a <= 100 && (b - a) % 25 === 0)).map(b => [a, b]));
requireValid(segments.length === 685);
function footprint(start, end, radius) {
  const points = [];
  for (let i = 0; i < 225; i++) {
    const u = Math.max(0, start % 25 - i % 25, i % 25 - end % 25);
    const v = Math.max(0, Math.floor(start / 25) - Math.floor(i / 25), Math.floor(i / 25) - Math.floor(end / 25));
    if (u * u + v * v <= radius * radius) points.push(i);
  }
  return points;
}

function applyPhysical(previous, h, start, end, depth) {
  const stock = new Uint8Array(previous), touch = footprint(start, end, h <= 4 ? 1 : 2);
  const low = Math.min(...touch.map(i => previous[i]));
  const rise = Math.max(0, depth - low - (h - 1) % 2);
  const level = low + Math.floor((3 - ((h - 1) >> 1) % 2) * rise / 3);
  for (const i of touch) stock[i] = Math.max(level, previous[i]);
  return { stock, touch, low, level, reply: stock[end] };
}
function inspectPhysical(s, previous, h) {
  requireValid(range(s.code, 1, 11185));
  if (s.code <= 225) {
    requireValid(s.start === s.code - 1 && s.end === s.start && !s.depth && !s.touch.length && sameBytes(s.stock, previous));
    return;
  }
  const [a, b] = segments[(s.code - 226) % 685], depth = 1 + Math.floor((s.code - 226) / 685);
  requireValid(s.start === a && s.end === b && s.depth === depth);
  const move = applyPhysical(previous, h, a, b, depth);
  requireValid(sameBytes(move.stock, s.stock) && sameBytes(move.touch, s.touch));
}

// Accept only a complete reply to the current numeric query.
function decodePaired(input, raw, full) {
  requireValid(input instanceof Uint8Array && [67, 87, 48, 49].every((v,i) => input[i] === v));
  const supplied = input[4] === 5;
  requireValid((input[4] === 4 || supplied) && input[5] === 1 && !input[6] && input.length === (supplied ? 463 : 15));
  const echo = new Uint8Array(input), source = new DataView(echo.buffer);
  const a = source.getUint16(7, true);
  requireValid(firstJob(a) && (!supplied || a < 7001));
  if (supplied) requireValid(source.getUint32(9, true) > 0);
  echo[1] = 82;
  requireValid(raw instanceof Uint8Array && echo.every((v, i) => raw[i] === v));
  let pos = echo.length;
  const data = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
  function byte() {
    return data.getUint8(pos++);
  }
  function short() {
    pos += 2;
    return data.getUint16(pos - 2, true);
  }
  function take(n) {
    requireValid(pos + n <= data.byteLength);
    pos += n;
    return raw.subarray(pos - n, pos);
  }
  function forecast() {
    const start = pos;
    const student = byte(), geometry = byte(), regions = byte(), distance = short(), count = short();
    requireValid(active.includes(student) && active.includes(geometry) && regions >= 1 && count > 0);
    requireValid(
      regions <= 4 && (regions === 1 ? distance < 65535 && count <= 1532 : distance === 65535 && count === 1),
    );
    const costs = Array.from({ length: 12 }, short), counts = take(21);
    requireValid(costs.every((v) => v <= 8 * count));
    return { student, geometry, regions, distance, count, costs, counts, record: raw.subarray(start, pos) };
  }
  const views = supplied ? [] : [forecast(), forecast()];
  const limits = supplied ? undefined : take(225), originalLimits = supplied ? undefined : take(225);
  const bands = [take(450), take(450)], original = take(225);
  requireValid(sameBytes(bands[0], standard(a)));
  const g = supplied ? input.slice(13) : standard(source.getUint16(9, true));
  for (let i = 0; i < 225; i++) {
    requireValid(original[i] === g[2 * i + 1] && g[2 * i] <= original[i] && original[i] <= 16);
  }
  if (!supplied) {
    let last = -1;
    for (const at of [11, 13]) {
      const i = input[at], cap = input[at + 1];
      if (i === 255 && !cap) { last = 225; continue; }
      requireValid(i > last && i < 225 && cap !== original[i] && range(cap, g[2 * i], 16));
      g[2 * i + 1] = cap;
      last = i;
    }
  }
  requireValid(sameBytes(g, bands[1]));
  if (full !== undefined) requireValid(full.length === 21);
  function tree(tag, prior, g) {
    requireValid(byte() === tag);
    const first = short(), n = byte();
    requireValid(n <= 4 && (first !== 0) === (n !== 0));
    const branches = Array.from({ length: n }, () => [byte(), byte(), short()]);
    requireValid(branches.every(([y, m, c], i) => y <= 16 && (!i || branches[i - 1][0] < y) &&
      m > 0 && (m & prior) === m && c <= 11185));
    const trials = [];
    for (const h of members(prior)) {
      requireValid(byte() === h);
      const length = byte(), terminal = byte(), declared = byte();
      const left = short(), loss = short(), optional = short();
      requireValid(length <= 2 && declared <= 1 && loss === 0 && !(declared && left));
      const steps = [];
      let mask = prior, expected = first, previous = fresh;
      for (let j = 0; j < length; j++) {
        const code = short(), start = byte(), end = byte(), depth = byte(), reading = byte(), after = byte();
        const touch = take(byte()), stock = take(225);
        requireValid(
          code && code === expected && end < 225 && start < 225 && depth <= 16 && reading === stock[end] &&
            (mask & after) === after && (after & bit(h)) && touch.every((i) => i < 225),
        );
        requireValid(stock.every((z, i) => previous[i] <= z && z <= g[2 * i + 1]));
        const step = { code, start, end, depth, reading, mask: after, touch, stock };
        inspectPhysical(step, previous, h);
        previous = stock;
        steps.push(step);
        mask = after;
        expected = j === 0 ? branches.find(([y, m]) => reading === y && after === m)?.[2] : 0;
      }
      requireValid(expected === 0 && terminal === mask);
      let need = 0, extra = 0;
      previous.forEach((v, i) => {
        const over = v - g[2 * i];
        need += Math.max(0, -over);
        extra += Math.max(0, over);
      });
      requireValid(left === need && optional === extra);
      trials[h] = { steps, mask, declared, left, optional };
    }
    // An inconsistent observation group would show a false set of possible
    // depths. Refuse the reply before any state can enter the cache.
    requireValid(sameBytes(unique(trials.filter(t => t?.steps.length).map(t => t.steps[0].reading)),
      branches.map(row => row[0])));
    for (const trial of trials.filter(Boolean)) {
      let group = members(prior);
      trial.steps.forEach((step, i) => {
        // A certain finish on the current group precludes a further paid action.
        requireValid(group.every((h) => trials[h].steps[i]?.code === step.code));
        requireValid(group.some(h => (i ? trials[h].steps[i - 1].stock : fresh).some((z, j) => z < g[2 * j])));
        group = group.filter((h) => trials[h].steps[i].reading === step.reading);
        requireValid(group.reduce((m, h) => m | bit(h), 0) === step.mask);
      });
      requireValid(group.every((h) => trials[h].steps.length === trial.steps.length));
      requireValid(trial.declared === Number(group.every((h) => trials[h].left === 0)));
    }
    return { prior, first, branches, trials };
  }
  const before = [], after = [];
  for (const k of policies) before[k] = tree(k, 255, bands[0]);
  for (const k of active) verifyPrice(a, k, before[k]);
  for (const [j, m] of masks.entries()) {
    after[m] = tree(m, m, bands[1]);
    const d = members(m).reduce((n, h) => n + after[m].trials[h].declared, 0);
    if (full !== undefined) requireValid(full[j] === d);
    for (const f of views) {
      requireValid(f.counts[j] === (f.regions > 1 ? d : 255));
    }
  }
  requireValid(pos === raw.byteLength);
  const scores = before.map((t) => {
    let a = 0, b = 0, both = 0, passes = 0;
    const earned = [];
    for (const h of bodies) {
      const x = t.trials[h], y = after[x.mask].trials[h];
      a += x.declared;
      b += y.declared;
      both += x.declared * y.declared;
      passes += Number(x.left === 0) + Number(y.left === 0);
      earned[h] = x.declared + y.declared;
    }
    return { a, b, both, passes, earned, total: a + b };
  });
  requireValid(scores.every((s) => s.total <= scores[8].total));
  return {
    rawView: views[0],
    effectiveView: views[1],
    limits,
    originalLimits,
    bands,
    original,
    before,
    after,
    scores,
  };
}
