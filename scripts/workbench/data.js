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

const scenarios = [
  [
    "Move a limit",
    "Center cap",
    "Edge cap",
    "Move the lower ceiling from the center to the edge of B. Does A still start with a calibration mark?",
    3,
    104,
    120,
    [3921, 4517],
    [3921, 4518],
  ],
  [
    "A missed switch",
    "Center cap",
    "Edge cap",
    "The tradeoff survives higher ceilings. Compare the learned and geometry messages on the second job.",
    3,
    104,
    120,
    [3921, 4113],
    [3921, 4114],
  ],
  [
    "A hidden finish",
    "Center cap",
    "Edge cap",
    "Under Learned, compare bodies 2 and 6 on the center cap. Which passes inspection without a declaration?",
    2,
    85,
    170,
    [4753, 4517],
    [4753, 4518],
  ],
  [
    "Less room to learn",
    "Witness at 7",
    "Witness at 4",
    "Keep B fixed. Lower the limit on A’s calibration patch. The depth-five experiment is lost.",
    4,
    104,
    120,
    [3921, 4517],
    [7001, 4517],
  ],
  [
    "Depth limit",
    "Depth 15",
    "Depth 16",
    "Increase both the demand and the ceiling. At 16, try providing A with the full future instead of a message.",
    5,
    112,
    120,
    [4699, 6001],
    [4699, 6002],
  ],
  [
    "Untouchable corners",
    "Caps 1 and 4",
    "Caps 4 and 1",
    "No cut reaches either left corner. Swap their ceilings, then pin a message to isolate the forecast error.",
    3,
    104,
    0,
    [3921, 4517, 0, 1, 200, 4],
    [3921, 4517, 0, 4, 200, 1],
  ],
  [
    "A false bridge",
    "Separate",
    "Connected",
    "No legal stroke can mark the gap at (16, 4). Under Drawing limits, Geometry switches methods. Try Effective limits.",
    3,
    104,
    116,
    [3921, 4517],
    [3921, 4517, 116, 1],
  ],
  [
    "Five lost pieces",
    "Ceiling 4",
    "Ceiling 16",
    "B cuts (13, 3) to 3 either way. Under Learned, use Effective limits on both sides. Which five pieces come back?",
    3,
    111,
    88,
    [3929, 4886],
    [3929, 4886, 88, 16],
  ],
  [
    "Two marked sites",
    "Limits 5 and 6",
    "Limits 6 and 5",
    "Both spots get cut on every body. Swap the ceilings, then compare drawing and effective limits.",
    3,
    104,
    88,
    [3921, 4517, 88, 5, 95, 6],
    [3921, 4517, 88, 6, 95, 5],
  ],
  [
    "When the tip matters",
    "Tip at 2",
    "Tip at 3",
    "With the center raised to 3, the tip changes what B can do. Does each forecast change the opening?",
    3,
    104,
    170,
    [3921, 4517, 120, 3, 170, 2],
    [3921, 4517, 120, 3],
  ],
  [
    "An unused possibility",
    "Tail at 3",
    "Tail at 2",
    "For each incoming belief, B keeps its plan. Can Effective limits prevent a net loss across both pieces under Learned?",
    3,
    104,
    123,
    [3921, 4517],
    [3921, 4517, 123, 2],
  ],
];
function preset(scene) {
  const s = scenarios[scene];
  return {
    scene,
    side: 0,
    mode: scene === 6 ? 1 : 0,
    pin: 0,
    body: s[4],
    phase: 0,
    actual: 0,
    reduced: 0,
    aSite: s[5],
    bSite: s[6],
    jobs: s.slice(7).map((row) => [...row, 255, 0, 255, 0].slice(0, 6)),
  };
}
function pack(s) {
  return [
    2,
    s.scene,
    s.side,
    s.mode,
    s.pin,
    s.body,
    s.phase,
    s.actual,
    s.aSite,
    s.bSite,
    ...s.jobs.flat(),
    s.reduced,
  ]
    .join(".");
}
function validate(job) {
  const [a, b, i, v, j, w] = job;
  const slot = (p, u) => p === 255 ? u === 0 : range(p, 0, 224) && range(u, 0, 16);
  requireValid(firstJob(a) && secondJob(b) && slot(i, v) && slot(j, w) && (j === 255 || j > i));
}
function unpack(hash) {
  if (!hash) return preset(0);
  requireValid(hash.length <= 140 && /^#[0-9]+(?:\.[0-9]+){21,22}$/.test(hash));
  const all = hash.slice(1).split(".").map(Number);
  const [v, scene, side, mode, pin, body, phase, actual, aSite, bSite] = all;
  const reduced = v === 1 ? 0 : all[22];
  requireValid(
    ((v === 1 && all.length === 22 && range(scene, 0, 6)) ||
      (v === 2 && all.length === 23 && range(scene, 0, scenarios.length - 1) && range(reduced, 0, 1))) &&
      range(side, 0, 1) &&
      range(mode, 0, 3) && active.includes(pin) && range(body, 1, 8) &&
      range(phase, 0, 11) && range(actual, 0, 1) && range(aSite, 0, 224) && range(bSite, 0, 224),
  );
  const jobs = [all.slice(10, 16), all.slice(16, 22)];
  jobs.forEach(validate);
  return { scene, side, mode, pin, body, phase, actual, aSite, bSite, jobs, reduced };
}
function request(job) {
  validate(job);
  const [a, b, ...edits] = job;
  return new Uint8Array([67, 87, 48, 49, 4, 1, 0, a, a >> 8, b, b >> 8, ...edits]);
}
const numericKey = (bytes) => bytes.reduce((key, b) => (key << 8n) + BigInt(b), 0n);
function editsOf(job) {
  return [job.slice(2, 4), job.slice(4, 6)].filter(([i]) => i < 225);
}

// Verify E directly from B's raw ceilings, including the original map.
// Dwell centers share the same domain at both radii. Every legal sweep
// in this lattice is a union of these discs.
function checkLimits(limits, ceiling) {
  const values = new Uint8Array(225);
  for (let y = 2; y <= 6; ++y) {
    for (let x = 2; x <= 22; ++x) {
      for (const radius of [1, 2]) {
        const disc = [];
        for (let j = -radius; j <= radius; ++j) {
          for (let i = -radius; i <= radius; ++i) {
            if (i * i + j * j <= radius * radius) disc.push((y + j) * 25 + x + i);
          }
        }
        const cap = Math.min(...disc.map(ceiling));
        for (const i of disc) values[i] = Math.max(values[i], cap);
      }
    }
  }
  requireValid(limits.every((v, i) => v === values[i]));
}
function sameProblem(p, q) {
  return p.limits.every((v, i) => v === q.limits[i] && p.bands[1][2 * i] === q.bands[1][2 * i]);
}

// Two equal predictor inputs must give identical records, including
// neighbor ties, distances, costs and every exact declaration count.
function agree(x, y) {
  requireValid(x.record.every((v, i) => y.record[i] === v));
}
function checkForecasts(x, y) {
  if (sameProblem(x, y)) agree(x.effectiveView, y.effectiveView);
  if (x.bands[1].every((v, i) => y.bands[1][i] === v)) agree(x.rawView, y.rawView);
}

// Accept only a complete reply to the current numeric query.
function decode(job, raw) {
  const echo = request(job);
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
  const rawView = forecast(), effectiveView = forecast(), limits = take(225), originalLimits = take(225);
  const bands = [take(450), take(450)], original = take(225);
  const edits = new Map(editsOf(job));
  for (let i = 0; i < 225; i++) {
    for (const g of bands) requireValid(g[2 * i] <= g[2 * i + 1] && g[2 * i + 1] <= 16);
    requireValid(original[i] <= 16 && original[i] >= bands[1][i * 2]);
    requireValid(bands[1][i * 2 + 1] === (edits.get(i) ?? original[i]));
  }
  checkLimits(limits, (i) => bands[1][2 * i + 1]);
  checkLimits(originalLimits, (i) => original[i]);
  const effective = limits.map((v, i) => Math.max(v, bands[1][2 * i]));
  if (effective.every((v, i) => v === bands[1][2 * i + 1])) agree(rawView, effectiveView);
  function tree(tag, prior, g) {
    requireValid(byte() === tag);
    const first = short(), n = byte();
    requireValid(n <= 4 && (first !== 0) === (n !== 0));
    const branches = Array.from({ length: n }, () => [byte(), byte(), short()]);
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
        previous = stock;
        steps.push({ code, start, end, depth, reading, mask: after, touch, stock });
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
    for (const trial of trials.filter(Boolean)) {
      let group = members(prior);
      trial.steps.forEach((step, i) => {
        requireValid(group.every((h) => trials[h].steps[i]?.code === step.code));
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
  for (const [j, m] of masks.entries()) {
    after[m] = tree(m, m, bands[1]);
    const d = members(m).reduce((n, h) => n + after[m].trials[h].declared, 0);
    for (const f of [rawView, effectiveView]) {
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
    rawView,
    effectiveView,
    limits,
    originalLimits,
    effective,
    bands,
    original,
    before,
    after,
    scores,
  };
}
function sameTree(t, u) {
  return t.first === u.first && t.branches.length === u.branches.length &&
    t.branches.every((b, i) => b.every((v, j) => v === u.branches[i][j]));
}

const fresh = new Uint8Array(225);
// At a request the observer knows the proposed path and possible readings.
// A reply reveals only its actual depth. An inspection never narrows support.
function visible(t, h, phase, actual) {
  if (phase < 0) return { phase, paid: 0, mask: 0, stocks: [fresh], options: [], feet: [], changed: [] };
  const trial = t.trials[h];
  const paid = phase >= 4 ? trial.steps.length : Math.floor((phase + 1) / 2);
  const mask = paid === 0 ? t.prior : trial.steps[paid - 1].mask;
  const index = phase >= 4 ? paid - 1 : Math.floor(phase / 2);
  const picked = actual ? [h] : members(mask);
  const column = (i) => picked.map((b) => t.trials[b].steps[i]);
  const stocks = paid ? column(paid - 1).map((s) => s.stock) : [fresh];
  const history = trial.steps.slice(0, paid).map((s) => [s.code, s.reading, s.mask]);
  const result = { phase, paid, mask, stocks, history, options: [], feet: [], changed: [] };
  if (index >= 0) {
    const was = index === 0 ? t.prior : trial.steps[index - 1].mask;
    const steps = column(index);
    const { code, start, end, depth } = steps[0];
    result.action = { code, start, end, depth };
    result.previous = was;
    result.options = unique(members(was).map((b) => t.trials[b].steps[index].reading));
    result.feet = steps.map((s) => s.touch);
    if (paid > index) {
      result.reply = steps[0].reading;
      const previous = index ? column(index - 1).map((s) => s.stock) : steps.map(() => fresh);
      result.changed = steps.map((s, r) => s.touch.filter((i) => s.stock[i] > previous[r][i]));
    }
  }
  if (phase >= 4) result.declared = trial.declared;
  if (phase >= 5 && actual) result.survey = [trial.left, trial.optional];
  return result;
}
