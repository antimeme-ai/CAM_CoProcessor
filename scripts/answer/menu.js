// Local cut identifiers 1..112 enumerate seven paths at depths 1..16.
// 113..115 name probes. Zero means stop in an action field only.
const slotOf = action => Math.floor((action - 1) / 16);
const depthOf = action => 1 + (action - 1) % 16;
const firstIndex = (h, first) => (h - 1) * 112 + first - 1;
const lastIndex = (h, first, last) => 4 * (firstIndex(h, first) * 112 + last - 1);
function firstRecord(q, h, first) {
  requireValid(range(h, 1, 8) && range(first, 1, 112));
  const i = firstIndex(h, first) * 17;
  return q.t.subarray(i, i + 17);
}
function lastRecord(q, h, first, last) {
  requireValid(range(h, 1, 8) && range(first, 1, 112) && range(last, 1, 112));
  const i = lastIndex(h, first, last);
  return q.u.subarray(i, i + 4);
}
function preview(book, job, model) {
  requireValid(book.methods.includes(model) && book.jobs.get(job.id) === job);
  const a = book.models.get(model)[job.matrix];
  return { t: new Uint8Array(a.t), u: new Uint8Array(a.u),
    caps: new Uint8Array(job.caps), needs: new Uint8Array(job.needs) };
}
function vary(q, h, first, last, field, value) {
  requireValid(range(h, 1, 8) && range(first, 1, 112) && range(last, 1, 112) &&
    range(field, 0, 3) && range(value, 0, 16));
  const u = new Uint8Array(q.u);
  u[lastIndex(h, first, last) + field] = value;
  return { t: q.t, u, caps: q.caps, needs: q.needs };
}

// Neither worker takes an actual member or its observations. Only the small
// search receives predicted records. The physical solver always sees raw B.
function menuRequest(original, edited) {
  const packed = new Uint8Array(833332), view = new DataView(packed.buffer);
  let i = 0;
  function word(n) { view.setUint32(i, n, true); i += 4; }
  function block(bytes, length) {
    requireValid(bytes instanceof Uint8Array && bytes.length === length);
    packed.set(bytes, i); i += length;
  }
  word(1); word(2); word(2);
  block(original.t, tSize); block(edited.t, tSize);
  block(original.u, uSize); block(edited.u, uSize);
  word(0); word(1);
  block(original.caps, 14); block(edited.caps, 14);
  block(original.needs, 2); block(edited.needs, 2);
  requireValid(i === packed.length);
  return packed;
}
function physicalRequest(a, b) {
  requireValid(firstJob(a) && a < 7001 && range(b.id, 1, 4294967295) && b.bands.length === 450);
  const input = new Uint8Array(463), view = new DataView(input.buffer);
  input.set([67, 87, 48, 49, 5, 1, 0]);
  view.setUint16(7, a, true);
  view.setUint32(9, b.id, true);
  input.set(b.bands, 13);
  return input;
}

function checkedPlans(book, problems, raw, issued) {
  requireValid(raw instanceof Uint8Array && raw.length === 420 && problems.length === 2);
  const both = problems.map((q, k) => {
    const winners = new Map(), counts = [];
    for (const [j, prior] of masks.entries()) {
      const i = k * 210 + j * 10;
      const row = raw.subarray(i, i + 10);
      winners.set(prior, verifyWinner(q, prior, row));
      counts.push(row[0]);
    }
    checkOptima(q, winners);
    return { winners, counts, ...project(book, counts) };
  });
  const a = both[0];
  requireValid(sameBytes(a.counts, issued.counts) && sameBytes(a.scores, issued.scores) && a.code === issued.code);
  return both;
}
