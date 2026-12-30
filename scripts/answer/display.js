// Format numerical data only. No user-authored text enters these templates.
const fields = ["High site", "Low site", "Floor", "Reply"];
const modelName = k => ["Wide", "JEPA", "Calibration"][[411, 111, 11].indexOf(k)];
const families = ["", "New relation", "New shape", "Detached"];
const categories = ["Ordinary", "Restricted", "Impossible"];
const nf = n => n.toLocaleString("en-US");
const signedNumber = n => n < 0 ? "−" + nf(-n) : n > 0 ? "+" + nf(n) : "0";
const list = m => members(m).join(", ");
const sum = group => group.reduce((a, b) => a + b, 0);
const personal = (x, k, h) => {
  const a = x.before[k].trials[h];
  return [a, x.after[a.mask].trials[h]];
};
const tag = (text, c = "") => `<span class="tag ${c}">${text}</span>`;
const table = (name, headings, rows) =>
  `<div class="scroll" tabindex="0" role="region" aria-label="${name}"><table aria-label="${name}">
  <thead><tr>${headings.map(t => `<th scope="col">${t}</th>`).join("")}</tr></thead>
  <tbody>${rows.join("")}</tbody></table></div>`;
const tr = (cols, attrs = "") =>
  `<tr ${attrs}><th scope="row">${cols[0]}</th>${cols.slice(1).map(t => `<td>${t}</td>`).join("")}</tr>`;
const tone = (n, v) => `<span class="ink${n}">${v}</span>`;
const pairLabel = (u, v) => tone(0, u) + " → " + tone(1, v);
const compare = (u, v) => u === v ? String(u) : pairLabel(u, v);
const sides = ["Issued", "Edited", "Calibration"];
const roleOf = k => tone(k, sides[k]);
function actionName(a) {
  if (!a) return "Stop";
  return a > 112 ? `Probe ${a}` : `Cut ${a}`;
}
function findings(x) {
  const issues = [];
  if (!x.coherent) issues.push("the first record cannot come from one uniform cut");
  if (!x.withinFirst) issues.push("the first floor exceeds the request");
  if (!x.minimum) issues.push("the floor drops below the old minimum");
  if (!x.withinLast) issues.push("the second floor exceeds both the request and old minimum");
  if (!x.endpoint) issues.push(`the endpoint must read ${Math.max(x.u[2], x.sample)} for that floor`);
  for (let j = 0; j < 2; j++) if (!x.markers[j]) issues.push(`the ${j ? "low" : "high"} site disagrees with the footprint`);
  return issues;
}
function warn(x) {
  const problems = findings(x);
  if (problems.length) return "Inconsistent prediction. " + problems.join(". ").replace(/(^|\. )([a-z])/g, (_, a, c) => a + c.toUpperCase()) + ".";
  if (x.sameT && x.sameU) return "The two records match simulated calibration.";
  return "These fields fit together but differ from simulated calibration.";
}
function editor(s, b, views, note, reference) {
  const [initial, edited] = views, j = s.field;
  const prior = initial.u[j], current = edited.u[j], measured = initial.trueU[j];
  show("category", `B ${b.id} · ${families[b.panel]} · ${categories[b.stratum]}`);
  $("category").dataset.stratum = b.stratum;
  $("change").dataset.edited = Number(prior !== current);
  show("change", prior !== current ? "One field edited · model unchanged" : note ? "Edit cleared · using issued depths" : "Using issued depths");
  show("address", `${modelName(s.model)} · ${s.first} → ${s.last}`);
  for (const [k, label] of fields.entries()) {
    const button = $("field" + k);
    button.setAttribute("aria-pressed", String(k === j));
    button.innerHTML = `<span>${label}</span><b>${compare(initial.u[k], edited.u[k])}</b>`;
  }
  $("depth").value = current;
  $("depth").setAttribute("aria-label", `Edited ${fields[j].toLowerCase()} depth`);
  show("priorDepth", prior);
  show("currentDepth", current);
  show("trueDepth", measured);
  show("reference", `Use calibration ${measured}`);
  show("restore", `Restore ${prior}`);
  $("consistency").className = findings(edited).length ? "issue" : "";
  show("consistency", warn(edited) + " " + `At the sample, calibration gives ${edited.before.stock[b.paths[slotOf(s.last)][1]]} before the second cut and ${edited.after.reply} after.`);
  const ref = named(reference, s.prior, s.hypothesis, s.first, s.last);
  const title = ["Body absent from this group", "Opening refused", "Finish after first cut",
    "Second cut refused", "Both cuts permitted"][ref.status];
  $("permission").className = ref.status === 4 ? "" : "caution";
  show("permission", `Calibration · Group ${s.prior} · ${title}`);
  drawReference(b, initial, s);
}

function effectOfReply(models, s) {
  if (s.field !== 3) return "";
  const [before, after] = models.map(q => named(q, s.prior, s.hypothesis, s.first, s.last));
  if (before.status !== 4 || after.status !== 4 || before.final === after.final) return "";
  const pair = members(before.final);
  if (pair.length !== 2 || !after.declared || before.declared || after.final !== bit(s.hypothesis)) return "";
  return `${modelName(s.model)} gives bodies ${pair.join(" and ")} the same reply of ${before.two.reading}. Only body ${s.hypothesis} meets both demands on this branch. A reply of ${after.two.reading} separates them. `;
}

function overview(s, b, p, x, models) {
  const codes = p.map(v => v.code), at = codes.map(k => b.paid[k]);
  const pair = codes.map(k => x.scores[k].total);
  const piece = codes.map(k => x.scores[k].earned[s.body]);
  const pop = at.map(v => v[0] + v[2]), passes = at.map(v => v[1] + v[3]);
  const summary = $("results").dataset;
  summary.issued = codes[0]; summary.edited = codes[1];
  summary.piece = piece.join(" "); summary.pair = pair.join(" ");
  summary.population = pop.join(" "); summary.survey = passes.join(" ");
  const tile = (key, numbers, label) =>
    `<div><span>${key}</span><strong>${pairLabel(...numbers)}</strong><small>${label}</small></div>`;
  put("decision", tile("Three-bit message", codes.map(bits), "Issued → edited") +
    tile(`Body ${s.body}`, piece, "Declared out of 2") +
    tile(`A ${s.a} · all bodies`, pair, "Declared out of 16") +
    tile("All 576 first jobs", pop.map(nf), "Declared out of 9,216"));
  const changed = masks.filter((m, j) => p[0].counts[j] !== p[1].counts[j]);
  const effect = changed.length ? `The predicted finish count changes for ${changed.length === 1 ? "group" : "groups"} ${changed.join(", ")}.` :
    "All 21 predicted finish counts stay the same.";
  const gain = pop[1] - pop[0], survey = passes[1] - passes[0], own = piece[1] - piece[0];
  const direct = own ? `For body ${s.body} on this pair, ${Math.abs(own)} ${Math.abs(own) === 1 ? "piece" : "pieces"} ${own > 0 ? "gained" : "lost"}.` :
    `Body ${s.body} keeps the same number of declarations.`;
  const more = codes[0] === codes[1] ? "The message is unchanged, so both jobs get identical plans." :
    `${direct} Across all first jobs, declarations change by ${signedNumber(gain)} and independent passes by ${signedNumber(survey)}.`;
  show("summary", effectOfReply(models, s) + effect + " " + more);
}

function statusOf(path) {
  return ["Body absent", "Opening refused", "Finish on first", "Second cut refused",
    path.declared ? "Could declare" : "Cannot declare", "Stop", "No second action"][path.status];
}
function branchOutput(path, side, winner, record) {
  const title = statusOf(path);
  const match = winner?.first === path.opening && winner?.next[path.h - 1] === path.following && path.status === 4;
  const message = ["The imagined body is outside this group.",
    `Blocked before any reading by ${path.blocked.join(", ")}.`,
    "All survivors meet both demands. The second cut must be skipped.",
    `Blocked after the first reading by ${path.blocked.join(", ")}.`,
    path.declared ? "Every final survivor meets both demands." : "A final survivor misses a demand."][path.status];
  const evidence = (step, group) => `<div class="observation">Reply <b>${step.reading}</b> → bodies <b>${list(group)}</b></div>`;
  const card = $("path" + side);
  card.dataset.status = path.status;
  card.innerHTML = `<h3>${roleOf(side)}</h3><b>${title}</b>
    ${path.one ? evidence(path.one, path.group) : ""}
    ${path.two ? evidence(path.two, path.final) : ""}
    <p>${message}</p>
    ${side < 2 ? `<p class="tiny">${match ? "The winning plan uses this branch." :
       path.status === 4 ? "A permissible branch outside the winning plan." :
       "The proposed two cuts do not execute in this group."}</p>` :
       path.status !== 4 ? '<p class="tiny">The reference marks are hypothetical here.</p>' : ""}
    ${side < 2 ? `<p class="tiny">${warn(record)}</p>` : ""}`;
}
function memberRows(path, side) {
  const entries = [];
  for (const [j, phases] of [path.first, path.second].entries()) {
    for (const t of phases) {
      entries.push(tr([roleOf(side), j + 1, t.h, t.high, t.low, t.floor ?? "—", t.cap ?? "—",
        t.reading, t.allowed ? "Yes" : "No", t.passes ? "Yes" : "No"]));
    }
  }
  return entries;
}
function recordDetails(s, b, views, paths) {
  const [x, y] = views;
  const labels = ["High marker", "Low marker", "Witness point",
    ...b.paths.map((p, i) => `Endpoint ${i + 1} ${coord(p[1])}`),
    ...b.paths.map((_, i) => `Minimum on path ${i + 1}`)];
  const cells = labels.map((label, i) => tr([label, x.t[i], x.implied[i], x.trueT[i]]));
  const recent = fields.map((label, i) => tr([label, x.u[i], y.u[i], x.trueU[i]]));
  const contacts = paths.flatMap((p, i) => memberRows(p, i));
  const alone = paths.map(p => p.status);
  const t = x.t[10 + slotOf(s.first)], first = x.t[3 + slotOf(s.first)];
  put("records", `<p><b>First cut ${s.first}</b> · Path ${slotOf(s.first)+1}, request ${depthOf(s.first)}.
    The forecast has floor ${t} and reads ${first} at this cut’s endpoint. The implied column uses a uniform first mark at that floor, without correcting the forecast.</p>
    ${table("First contact",["First mark","Issued","Implied","Calibration"],cells)}
    <p><b>Second cut ${s.last}</b> · Path ${slotOf(s.last)+1}, request ${depthOf(s.last)}.
    The forecast starts at minimum ${x.old} and endpoint ${x.sample}. Calibration starts at ${x.after.low} and ${x.before.stock[b.paths[slotOf(s.last)][1]]}.</p>
    ${table("Second contact",["Second mark","Issued","Edited","Calibration"],recent)}
    <p>Each row below concerns one member, including proposals the group would refuse. A floor above the cap prevents the cut even when the predicted endpoint looks plausible.</p>
    ${alone.every(n=>n===0) ? "<p>The selected starting group excludes this body.</p>" :
      table("Named proposals", ["Record","Cut","Body","High","Low","Floor","Cap","Reply","Fits cap","Meets demands"],contacts)}`);
}
function winnerText(w) {
  if (!w.first) return "Stop";
  const branches = new Map();
  for (const p of w.paths.filter(Boolean)) {
    const key = p.one.reading;
    if (!branches.has(key)) branches.set(key, p);
  }
  return `<b>${actionName(w.first)}</b><br>` + Array.from(branches.keys()).sort((a,b)=>a-b).map(r=>{
    const p = branches.get(r);
    return `${r} → ${p.status === 2 ? "Finish" : actionName(p.following)}`;
  }).join(" · ");
}
function chosenPath(w) {
  const row = w.paths.filter(Boolean).map(p=>tr([p.h, p.one?.reading ?? "—", p.group === null ? "—" : list(p.group),
    p.status === 2 ? "Finish" : !p.opening ? "—" : actionName(p.following), p.two?.reading ?? "—",
    list(p.final ?? p.prior), p.declared ? "Yes" : "No"]));
  return table("Winning policy by member",
    ["Body","Reply 1","Survivors","After reply","Reply 2","Final group","Declare"],row);
}
function branches(s, b, models, plans, records) {
  const proposed = models.map(q => named(q, s.prior, s.hypothesis, s.first, s.last));
  const alone = models.map(q => named(q, bit(s.hypothesis), s.hypothesis, s.first, s.last));
  for (const [i, path] of proposed.entries()) branchOutput(path, i, plans[i]?.winners.get(s.prior), records[i]);
  put("branchNote", `Body ${s.hypothesis} alone · ${alone.map((q,i) => `${sides[i]} — ${statusOf(q).toLowerCase()}`).join(" · ")}.
    <span class="small">This is a hypothetical branch on B. Only the winning counts enter pricing.</span>`);
  recordDetails(s, b, records, proposed);
  const listRows = masks.map((m, j) => {
    const [u,v] = plans.map(p => p.winners.get(m));
    return tr([`${m}<br><small>${list(m)}</small>`, u.count, v.count, b.full[j],
      winnerText(u), winnerText(v)], `id="support${m}" data-counts="${u.count} ${v.count}" class="${m === s.prior ? "current" : u.count !== v.count ? "changed" : ""}"`);
  });
  const selected = plans.map((p, i) => {
    const w = p.winners.get(s.prior);
    return `<h3>${roleOf(i)} · ${actionName(w.first)} on group ${s.prior}</h3>${chosenPath(w)}`;
  }).join("");
  put("winners", selected + `<p>First cut, then reply → continuation. Stop is voluntary. Finish is compulsory.
    Cut numbers here are local to the seven paths. Probes 113–115 sample the high marker, low marker and witness point. Full counts use all physical centerlines.</p>` +
    table("Winning plans", ["Group and bodies","Issued","Edit","Full","Issued plan","Edited plan"], listRows));
}

function prices(book, b, plans) {
  const values = active.map((k, j) => {
    const [one, two] = plans.map((p, i) => p.code === k ?
      tone(i, `<b>${nf(p.scores[j])} ✓</b>`) : nf(p.scores[j]));
    const earned = b.paid[k][0] + b.paid[k][2];
    return tr([`<code>${bits(k)}</code>`, one, two, signedNumber(plans[1].scores[j] - plans[0].scores[j])],
      `id="price${k}" data-earned="${earned}" class="${plans.some(p => p.code === k) ? "current" : ""}"`);
  });
  const won = plans.map(p => bits(p.code));
  const tie = plans.map(p => active.filter((k,j) => p.scores[j] === Math.max(...p.scores)).map(bits));
  const ties = tie.map((c,i) => c.length === 1 ? "" :
    `${sides[i]} scores tie at ${c.join(" and ")}. ${c[0]} wins.`).join(" ");
  put("prices", table("Projected scores",["Message","Issued","Edited","Change"],values));
  show("priceNote", `The selected message ${won[0] === won[1] ? "stays at "+won[0] : "changes from "+won[0]+" to "+won[1]}. ${ties} These scores estimate declarations across fitting jobs. The actual work is counted separately below.`);
  const gap = (p, m) => sum(members(m).map(h => p.counts[masks.indexOf(bit(h))])) - p.counts[masks.indexOf(m)];
  const costs = chargeMasks.map((m, j) => tr([j ? String(m) : "6 + 96",
    plans[0].losses[j], plans[1].losses[j], ...book.projection.map(c => c[j+1])]));
  costs.unshift(tr(["A declared","—","—",...book.projection.map(c=>nf(c[0]))]));
  const solo = plans.map(p => sum(bodies.map(h => p.counts[masks.indexOf(bit(h))])));
  put("projection", `<p>First add the eight single-body counts (issued ${solo[0]}, edited ${solo[1]}) and multiply by 768. Add the A declarations for that message. Subtract each group penalty times its frequency in the column.</p>
    <p>A penalty is the sum of singleton counts minus the group count. Groups 6 and 96 always occur together. Their edited penalties are ${gap(plans[1],6)} and ${gap(plans[1],96)}.</p>` +
    table("Projection coefficients", ["Group","Issued penalty","Edit penalty",...active.map(bits)], costs));
}

// Discard the private fields before constructing the paid transcript.
function paidInfo(x, k, h) {
  return personal(x, k, h).map(t => ({
    events: t.steps.map(({code, start, end, depth, reading, mask}) =>
      ({code, start, end, depth, reading, mask})),
    mask: t.mask, declared: t.declared,
  }));
}
function trail(row, piece, entering) {
  const moves = row.events.map((s, j) => {
    const description = s.depth ? `Cut ${s.code} · depth ${s.depth}` : `Probe ${s.code}`;
    const where = coord(s.start) + (s.start !== s.end ? " → " + coord(s.end) : "");
    return `<li data-code="${s.code}" data-reading="${s.reading}" data-mask="${s.mask}">
      <span class="step">${j+1}</span><div><b>${description}</b><span>${where}</span></div>
      <div>Read <b>${s.reading}</b><span>Bodies ${list(s.mask)}</span></div></li>`;
  });
  return `<div class="trial"><h4>${piece} · fresh blank ${tag(row.declared ? "Declared" : "No declaration", row.declared ? "yes" : "")}</h4>
    <div class="tiny">Start with ${list(entering)}</div>
    <ol>${moves.join("") || "<li>Stop without a request</li>"}</ol>
    <div class="tiny">End group ${row.mask} · ${list(row.mask)}</div></div>`;
}
function timeline(plans, x, s) {
  const traces = plans.map(p=>paidInfo(x,p.code,s.body));
  const identifiers = [`A ${s.a}`, `B ${s.b}`];
  for (const [k,pair] of traces.entries()) {
    put("paid"+k, `<h3>${roleOf(k)} · ${bits(plans[k].code)}</h3>` +
      trail(pair[0],identifiers[0],255) + trail(pair[1],identifiers[1],pair[0].mask));
  }
  let diff = "The paid requests and replies agree on this path.";
  outer: for (let i=0; i<2; ++i) {
    for (let j=0; j<2; ++j) {
      const [a,b]=traces.map(p=>p[i].events[j]?.code??0);
      if (a!==b) {
        diff = `First change on ${identifiers[i]}, action ${j+1}. ${a || "Stop"} becomes ${b || "a stop"}.`;
        break outer;
      }
    }
  }
  show("difference",diff);
}
function surface(t, g, side, i, name) {
  const id = "stock" + side + (i ? "b" : "a");
  const pass = t.left === 0;
  const verdict = !pass ? "Unfinished" : t.declared ? "Pass · declared" : "Pass · undeclared";
  return `<div id="${id}" class="surface" data-left="${t.left}" data-declared="${t.declared}">
    <h4>${name} · short ${t.left} ${tag(verdict, !pass ? "loss" : t.declared ? "yes" : "ambiguous")}</h4>
    ${finalGrid(g, t, name)}</div>`;
}
function audit(plans, x, s, b) {
  const codes = plans.map(p => p.code);
  for (const [j,k] of codes.entries()) {
    const cases=personal(x,k,s.body);
    put("stock"+j, `<h3>${roleOf(j)} · ${bits(k)} · Body ${s.body}</h3>` +
      cases.map((t,i)=>surface(t, x.bands[i],j,i, i ? "B" : "A")).join(""));
  }
  const decision = t => t.declared ? "Declared" : t.left ? "Short "+t.left : tone(0,"Pass only");
  const details=bodies.map(h=>{
    const [u,v]=codes.map(k=>personal(x,k,h));
    return tr([`<button data-member="${h}" aria-label="Inspect body ${h}" aria-pressed="${h===s.body}">${h}</button>`,
      ...u.map(decision), ...v.map(decision), compare(...codes.map(k=>x.scores[k].earned[h]))],
      h === s.body ? 'class="current"' : "");
  });
  put("allBodies", `<h3>All bodies on A ${s.a} and B ${s.b}</h3>
    <p>Choose a body to see its two surfaces. “Pass only” means the survey passes but the tool lacks evidence to declare.</p>` +
    table("Individual outcomes", ["Body","Issued A","Issued B","Edited A","Edited B","Declared"],details));
  function pay(rows) {
    return table("Payments across 576 first jobs", ["Count","Issued","Edited","Change"],rows.map(([label,i])=>{
      const [u,v]=codes.map(k=>sum(i.map(j=>b.paid[k][j])));
      return tr([label,nf(u),nf(v),signedNumber(v-u)]);
    }));
  }
  show("populationTitle", `B ${s.b} with every first job`);
  put("payments", pay([["A declared",[0]],["B declared",[2]],["Total declared",[0,2]],
    ["A passes",[1]],["B passes",[3]],["Total passing",[1,3]]]));
  show("ledger","Each column counts 576 first jobs × 8 bodies × 2 blanks. These are aggregate outcomes from original physical trials at the two prices. The forecasts have no access to them.");
}
function display(book, s, b, models, records, plans, x) {
  overview(s,b,plans,x,models);
  branches(s,b,models,plans,records);
  prices(book,b,plans);
  timeline(plans,x,s);
  audit(plans,x,s,b);
}
