// No page request for numerical resources. Read two fixed-size local streams.
const tSize = 8 * 112 * 17, uSize = 8 * 112 * 112 * 4;
const chargeMasks = [6, 12, 17, 34, 68, 102, 136, 192, 196, 204, 238, 255];
const membership = masks.map(members);
async function unpackResource(compressed, identify, length) {
  const decompressed = new Blob([compressed]).stream().pipeThrough(new DecompressionStream("deflate"));
  const bytes = new Uint8Array(length), reader = decompressed.getReader();
  let end = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      requireValid(end + value.length <= length);
      bytes.set(value, end);
      end += value.length;
    }
  } finally { await reader.cancel(); }
  requireValid(end === length);
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  if (Array.from(digest, v => v.toString(16).padStart(2, "0")).join("") !== identify)
    throw Error("The numerical release has a different identity.");
  return bytes;
}

// Recreate the seven ordered centerlines from the demands alone.
function pathsAt(targets) {
  const paths = [[104, 104]];
  for (const pos of targets) {
    const y = Math.floor(pos / 25);
    const step = y === 4 ? (pos % 25 < 14 ? 1 : -1) : (y < 4 ? 25 : -25);
    const a = pos + step, b = a + step;
    requireValid(centers.includes(a) && centers.includes(b));
    paths.push([a, a], [b, b], [Math.min(a, b), Math.max(a, b)]);
  }
  requireValid(unique(paths.map(([a, b]) => a * 225 + b)).length === 7);
  return paths;
}
function masksValid(counts) {
  return counts.length === masks.length && counts.every((n, i) => range(n, 0, membership[i].length));
}

// The first charge coefficient buys the two always paired groups, 6 and 96.
// These are signed fitting-population totals. Never substitute actual earnings.
function project(book, counts) {
  requireValid(masksValid(counts));
  const alone = bodies.map(h => counts[masks.indexOf(bit(h))]);
  const sum = people => people.reduce((n, h) => n + alone[h - 1], 0);
  const gap = m => sum(members(m)) - counts[masks.indexOf(m)];
  const losses = chargeMasks.map(gap);
  losses[0] += gap(96);
  const scores = book.projection.map(p =>
    768 * sum(bodies) + p[0] - losses.reduce((n, v, j) => n + p[j + 1] * v, 0));
  return { losses, scores, code: active[scores.indexOf(Math.max(...scores))] };
}

function readBook(bytes, commands) {
  requireValid(bytes.length === 22571076 && commands.length === 640296);
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.length);
  const audit = new DataView(commands.buffer, commands.byteOffset, commands.length);
  let i = 0;
  const byte = () => bytes[i++];
  const short = () => view.getUint16((i += 2) - 2, true);
  const signed = () => view.getInt16((i += 2) - 2, true);
  const take = n => bytes.subarray(i, i += n);
  requireValid(sameBytes(take(8), [67, 65, 77, 79, 78, 69, 48, 49]));
  requireValid(sameBytes(Array.from({ length: 4 }, short), [576, 1960, 17, 3]));
  const methods = Array.from({ length: 3 }, short);
  requireValid(sameBytes(methods, [411, 111, 11]) && sameBytes(take(21), masks) &&
    sameBytes(take(7), active) && sameBytes(take(12), chargeMasks));
  const projection = active.map(() => Array.from({ length: 13 }, short));
  requireValid(projection.every(p => p[0] <= 6144 && p.slice(1).every(n => n <= 768)));
  const first = Array.from({ length: 576 }, short);
  requireValid(first.every((v, j) => v === 3921 + Math.floor(j / 192) * 384 + j % 192));
  const book = { first, methods, projection, jobs: new Map(), models: new Map() };
  const panels = [0, 0, 0, 0], types = [0, 0, 0], used = new Set();
  let previous = 0;
  for (let j = 0; j < 1960; ++j) {
    const id = view.getUint32(i, true);
    i += 4;
    const panel = byte(), stratum = byte(), matrix = byte();
    requireValid(id > previous && id === audit.getUint32(16 + j * 215, true) &&
      range(panel, 1, 3) && range(stratum, 0, 2) && range(matrix, 0, 16));
    previous = id;
    panels[panel]++;
    types[stratum]++;
    used.add(matrix);
    const targets = take(2), paths = pathsAt(targets);
    requireValid(sameBytes(take(14), paths.flat()));
    const caps = take(14), needs = take(2), bands = take(450);
    requireValid(needs[0] > needs[1] && needs[1] > 0 &&
      targets.every((s, j) => bands[s * 2] === needs[j]));
    for (let s = 0; s < 225; s++) {
      const low = bands[2 * s], hi = bands[2 * s + 1];
      requireValid(low <= hi && hi <= 16 && (!low || targets.includes(s)));
    }
    const areas = [1, 2].map(r => paths.map(([a, b]) => footprint(a, b, r)));
    for (let j = 0; j < 14; j++) {
      const points = areas[Math.floor(j / 7)][j % 7];
      requireValid(Math.min(...points.map(s => bands[s * 2 + 1])) === caps[j]);
    }
    book.jobs.set(id, { id, panel, stratum, matrix, targets, paths, areas, caps, needs, bands });
  }
  requireValid(used.size === 17 && sameBytes(panels, [0, 448, 1080, 432]) && sameBytes(types, [1876, 42, 42]));
  const start = i;
  for (const k of methods) {
    book.models.set(k, Array.from({ length: 17 }, () => ({ t: take(tSize), u: take(uSize) })));
  }
  for (let j = start; j < i; ++j) requireValid(bytes[j] <= 16);
  let row = 0;
  const profiles = [];
  for (const b of book.jobs.values()) {
    b.issued = new Map();
    for (const k of methods) {
      const counts = take(21), code = byte(), scores = active.map(signed);
      const original = project(book, counts);
      requireValid(original.code === code && sameBytes(scores, original.scores));
      b.issued.set(k, { counts, code, scores });
    }
    b.full = take(21);
    requireValid(masksValid(b.full) && b.full.every((n, j) => b.issued.get(11).counts[j] <= n));
    const key = commands[16 + row++ * 215 + 4];
    requireValid(key < 38 && (profiles[key] === undefined || sameBytes(profiles[key], b.full)));
    profiles[key] = b.full;
    b.paid = [];
    for (const k of active) {
      const v = b.paid[k] = Array.from({ length: 4 }, short);
      requireValid(v[0] <= v[1] && v[1] <= 4608 && v[2] <= v[3] && v[3] <= 4608);
    }
  }
  requireValid(i === bytes.length && profiles.filter(Boolean).length === 38);
  return book;
}
