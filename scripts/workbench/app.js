// Computation and presentation have separate lifetimes. Two independent
// generations guard replacements, including switching back to the same job.
let state = preset(0);
let ticket = 0;
const cache = new Map(), slots = [{}, {}];
let workerURL, lastJob, lastSite, restoreSite;
const jobKey = () =>
  slots[state.side].key === null ? null : (slots[state.side].key << 1n) + BigInt(state.side);
const siteKeyNow = () => (jobKey() << 8n) + BigInt(state.bSite);
function clearDraft() {
  lastSite = lastJob = restoreSite = undefined;
}
function integer(input) {
  return /^[0-9]+$/.test(input.value) ? Number(input.value) : NaN;
}
const ready = () => slots.every((s) => s.data);
const current = () => slots[state.side].data;
const viewOf = (p) => state.reduced ? p.effectiveView : p.rawView;
const code = (p) => {
  const f = viewOf(p);
  return [f.student, f.geometry, 8, state.pin][state.mode];
};
const results = (p) => p.scores[code(p)];
const selector = (side) => side ? "right" : "left";
function release(slot) {
  slot.worker?.terminate();
  slot.worker = null;
  slot.ticket = ++ticket;
}
function resetSlot(slot) {
  release(slot);
  slot.key = null;
  slot.data = null;
}
function status(value, text) {
  document.documentElement.dataset.ready = value;
  show("status", text);
}
function reject(message) {
  cache.clear();
  clearDraft();
  slots.forEach(resetSlot);
  $("warning").hidden = false;
  show("warning", message + " Use Reset to restore the guided experiment.");
  $("pending").hidden = $("live").hidden = $("evaluation").hidden = true;
  updateButtons();
  status("error", "Unable to run");
}
function sync(side) {
  const job = state.jobs[side], input = request(job), key = numericKey(input), slot = slots[side];
  if (slot.key === key) return;
  resetSlot(slot);
  slot.key = key;
  if (cache.has(key)) {
    slot.data = cache.get(key);
    return;
  }
  if (!workerURL) {
    workerURL = URL.createObjectURL(new Blob([$("runtime").textContent], { type: "text/javascript" }));
  }
  const worker = slot.worker = new Worker(workerURL);
  const t = slot.ticket;
  worker.onerror = (event) => {
    event.preventDefault();
    if (slot.ticket === t) reject("The browser could not run the local worker.");
  };
  worker.onmessageerror = () => {
    if (slot.ticket === t) reject("The worker returned unreadable data.");
  };
  worker.onmessage = ({ data }) => {
    if (slot.ticket !== t) return;
    if (!Array.isArray(data) || data[0] !== t || data[1] !== 0) {
      reject("The solver rejected this view. Check job numbers and the two edited limits.");
      return;
    }
    try {
      const answer = decode(job, data[2]);
      for (const other of cache.values()) checkForecasts(answer, other);
      cache.set(key, answer);
      if (cache.size > 12) cache.delete(cache.keys().next().value);
      slot.data = answer;
      release(slot);
      render();
    } catch (e) {
      reject("This run was incomplete. " + e.message);
    }
  };
  worker.postMessage([t, input, $("binary").textContent.trim()]);
}
function save(push) {
  const hash = "#" + pack(state);
  if (location.hash !== hash) history[push ? "pushState" : "replaceState"](null, "", hash);
}
function change(next, push = true) {
  try {
    if (!window.Worker || !window.WebAssembly) {
      throw Error("This experiment requires Web Workers and WebAssembly.");
    }
    state = next;
    $("warning").hidden = true;
    if (lastJob === undefined) show("jobError", "");
    for (const i of [0, 1]) sync(i);
    save(push);
    render();
  } catch (e) {
    reject(e.message);
  }
}
function restore() {
  clearDraft();
  try {
    change(unpack(location.hash), false);
  } catch {
    reject("The address contains an invalid experiment.");
  }
}

function updateButtons() {
  const s = scenarios[state.scene];
  const guided = preset(state.scene).jobs.every((job, i) => job.every((n, j) => n === state.jobs[i][j]));

  for (const [i, slot] of slots.entries()) {
    const btn = $(selector(i)), p = slot.data, [x, y] = state.jobs[i];
    btn.setAttribute("aria-pressed", i === state.side);
    const name = guided ? s[1 + i] : (i ? "Variant II" : "Variant I");
    const k = p ? code(p) : null;
    const mark = editsOf(state.jobs[i]).length ? " · edited" : "";
    const title =
      `<span class="variantName"><strong>${name}</strong><span>A ${x} → B ${y}${mark}</span></span>`;
    const message = p ? (k === 8 ? "Full" : bits(k)) : "···";
    const score = p ? results(p).total : "–";
    btn.dataset.code = k ?? "";
    btn.dataset.total = p ? results(p).total : "";
    btn.dataset.opening = p ? p.before[k].first : "";
    btn.innerHTML = `<span class="radio"></span>${title}<span class="choice"><span>${
      k === 8 ? "Lookahead" : state.mode === 3 ? "Pinned" : "Message"
    }</span><b>${message}</b></span><span class="count"><span>Accepted</span><strong>${score}</strong> / 16</span>`;
  }
  const identical = (i) => slots[0].data.bands[i].every((v, j) => v === slots[1].data.bands[i][j]);
  let prompt = "Select a variant to inspect its limits.";
  if (guided) prompt = s[3];
  else if (ready()) {
    const currentMatches = identical(0), futureMatches = identical(1);
    if (currentMatches && futureMatches) prompt = "Both pairs now have identical limits.";
    else if (currentMatches) prompt = "Only the future drawing changes. Pin one message to hold A fixed.";
    else if (futureMatches) prompt = "Only the current job changes. Compare the two A decisions.";
    else prompt = "Both jobs change. Select a variant to inspect its limits.";
  }
  show("prompt", prompt);
  $("scene").value = state.scene;
  $("pin").value = state.mode === 3 ? state.pin : 8;
  $("pin").classList.toggle("selected", state.mode === 3);
  $("body").value = state.body;
  $("raw").setAttribute("aria-pressed", !state.reduced);
  $("effective").setAttribute("aria-pressed", !!state.reduced);
  $("actual").setAttribute("aria-pressed", Boolean(state.actual));
  document.querySelectorAll("[data-mode]").forEach((b) =>
    b.setAttribute("aria-pressed", Number(b.dataset.mode) === state.mode)
  );
  if ($("jobs").hidden || lastJob !== jobKey()) fillJobs();
}
function fillJobs() {
  show("jobError", "");
  lastJob = jobKey();
  const [a, b] = state.jobs[state.side];
  $("aNum").value = a;
  $("bNum").value = b;
}
function alternative(p) {
  const k = code(p), a = p.before[k], trial = a.trials[state.body];
  return [a, p.after[trial.mask]];
}
function render() {
  if (ready()) checkForecasts(slots[0].data, slots[1].data);
  updateButtons();
  const p = current();
  $("pending").hidden = !!p;
  $("live").hidden = !p;
  $("evaluation").hidden = !ready();
  if (p) {
    const other = slots[1 - state.side].data, trees = alternative(p);
    const side = Number(state.phase >= 6), base = side * 6, t = trees[side].trials[state.body];
    if (state.phase < base + 4 && state.phase >= base + 2 * t.steps.length) {
      state.phase = base + 4;
      save(false);
    }
    const now = state.phase - base;
    const rec = trees.map((tree, i) =>
      visible(tree, state.body, i === side ? now : i === 0 ? 5 : -1, state.actual)
    );
    const k = code(p);
    const title =
      ["Learned · Joint 11", "Geometry", "Full advance · privileged", "Pinned message"][state.mode];
    show("policy", k === 8 ? title : `${title}   →   ${bits(k)}`);
    show(
      "inferenceNote",
      state.actual
        ? `Simulator stock · body ${state.body}`
        : side
        ? "Fresh B · carries only the earned belief"
        : k === 8
        ? "Values for all future beliefs"
        : "A receives one three-bit message",
    );
    $("observer").classList.toggle("truth", !!state.actual);
    for (const i of [0, 1]) displayGrid(i, rec[i], p, other);
    timeline(rec[side], side);
    inspectLimits(p);
    editor(p);
    if (restoreSite !== undefined) {
      if (restoreSite === siteKeyNow() && document.activeElement === document.body) {
        ($("limit").disabled ? $("gridB") : $("limit")).focus({ preventScroll: true });
      }
      restoreSite = undefined;
    }
    if (ready()) evaluateResults(p);
  }
  status(ready() ? "yes" : "no", ready() ? "Solved locally" : "Solving locally");
}

function timeline(r, i) {
  const l = which(i), a = r.action;
  const reading = r.reply !== undefined, phase = r.phase, reply = r.reply;
  const stage = phase === 4 ? "Decision" : phase === 5 ? "Survey" : reading ? "Reply" : "Request";
  const round = phase < 4 ? 1 + Math.floor(phase / 2) : "";
  $("step").dataset.step = state.phase;
  show("step", `${l}${round} · ${stage} · ${r.paid}/2 paid`);
  let title = "", explanation = "";
  if (phase === 4) {
    title = r.declared ? "Declare complete" : "Withhold completion";
    explanation = r.declared
      ? "Every compatible stock meets both limits. Inspection follows."
      : "At least one compatible stock falls short. Inspection follows.";
  } else if (phase === 5) {
    title = r.survey
      ? r.survey[0] === 0 ? "Physical pass" : `${r.survey[0]} units of work left`
      : "Inspection recorded separately";
    explanation = r.survey
      ? `${r.survey[1]} units of optional stock removed. ${r.declared ? "Accepted." : "No declaration."}`
      : "Only the evaluator sees the survey. Switch on simulator stock for the true outcome.";
  } else {
    const options = r.options.join(" or ");
    const loc = coord(a.end);
    if (!reading) {
      const what = !a.depth
        ? "Probe"
        : a.start === a.end
        ? `Cut to ${a.depth} at`
        : `Sweep to ${a.depth} from ${coord(a.start)} to`;
      title = `${what} ${loc}`;
      explanation = `Request ${a.code} · ${
        r.options.length > 1 ? "Possible readings" : "Expected reading"
      } ${options}.`;
    } else {
      title = `Read ${reply} at ${loc}`;
      const shape = !a.depth
        ? "Probe only. Stock unchanged."
        : state.actual
        ? `${r.changed[0].length} of ${r.feet[0].length} footprint sites changed.`
        : `${unique(r.changed.map((s) => s.length)).join(" or ")} sites changed.`;
      explanation = `Request ${a.code} · possible bodies ${members(r.previous).length} → ${
        members(r.mask).length
      } · ${shape}`;
    }
  }
  show("event", title);
  show("explain", explanation);
  const survivors = members(r.mask);
  show("possible", survivors.length === 1 ? "One body identified" : `${survivors.length} possible bodies`);
  show("mask", "Mask " + r.mask);
  $("bodies").innerHTML = bodies.map((h) => {
    const yes = survivors.includes(h);
    const label = `Body ${h} ${yes ? "possible" : "ruled out"} · radius ${h <= 4 ? 1 : 2} · gain ${
      (h - 1) % 4 < 2 ? 3 : 2
    }/3 · loss ${(h - 1) % 2}`;
    return `<span class="${yes ? "on" : ""}" aria-label="${label}" title="${label}">${h}</span>`;
  }).join("");
  $("back").disabled = state.phase === 0;
  $("next").disabled = state.phase === 11;
  const hasSecond = phase === 1 && alternative(current())[i].trials[state.body].steps.length > 1;
  show(
    "next",
    phase === 5
      ? (i ? "Finished" : "Start B →")
      : phase === 4
      ? "Inspect →"
      : phase === 2 || phase === 0
      ? "Read sensor →"
      : hasSecond
      ? "Next request →"
      : "Decide →",
  );
}
function inspectLimits(p) {
  const i = state.bSite, g = p.bands[1];
  const lower = g[i * 2], raw = g[i * 2 + 1], limit = p.limits[i], effective = p.effective[i];
  const count = p.limits.reduce((n, v, j) => n + Number(g[2 * j] > v), 0);
  const same = p.limits.every((v, j) => p.originalLimits[j] === v);
  const changed = p.effective.reduce((n, v, j) => n + Number(g[2 * j + 1] !== v), 0);
  Object.assign($("cellLimits").dataset, { lower, raw, limit, effective });
  const impossible = lower > limit;
  show(
    "cellLimits",
    `Need ${lower} · Drawing ${raw} · Contact ${limit} · Effective ${effective}${
      impossible ? " · Unreachable" : ""
    }`,
  );
  $("cellLimits").classList.toggle("unreachable", impossible);
  Object.assign($("limitMap").dataset, { same: Number(same), impossible: count });
  const warning = count ? ` · ${count} unreachable ${count === 1 ? "demand" : "demands"}` : "";
  const relation = editsOf(state.jobs[state.side]).length
    ? (same ? "Original contact limits preserved" : "Contact limits changed from original")
    : "Unedited drawing";
  show(
    "limitMap",
    `${relation} · ${changed} ${
      changed === 1 ? "ceiling tightens" : "ceilings tighten"
    } in the effective view${warning}`,
  );
  $("impossibleKey").hidden = !count;
  $("limitMap").classList.toggle("unreachable", !!count);
}
function editor(p) {
  if (lastSite === siteKeyNow()) return;
  lastSite = siteKeyNow();
  const job = state.jobs[state.side], changes = editsOf(job), g = p.bands[1], i = state.bSite;
  const original = p.original[i], lo = g[2 * i], hi = g[2 * i + 1];
  const busy = changes.length === 2 && original === hi;
  show("editorLabel", `Edit B ceiling at ${coord(i)}`);
  const note = changes.map(([site, v]) => `${coord(site)} ${p.original[site]}→${v}`).join("  ·  ");
  show(
    "edits",
    busy
      ? "Two edits used. Select an edited site or clear both."
      : note || `From ${lo} to 16 · select up to two sites on B`,
  );
  $("limit").value = hi;
  $("limit").min = lo;
  $("limit").disabled = $("set").disabled = busy;
  $("undo").disabled = original === hi;
  $("clear").disabled = !changes.length;
  show("editError", "");
}
// These are completed paired trials. Neither the observer nor either
// planner can consult the evaluator's comparison.
function comparePieces(x, y) {
  function pair(p, h) {
    const a = p.before[code(p)].trials[h];
    return a.declared + 2 * p.after[a.mask].trials[h].declared;
  }
  const old = $("pieces").querySelector("button:focus")?.dataset.body;
  const evidence = bodies.map((h) => [h, pair(x, h), pair(y, h)]);
  const name = ["neither", "A only", "B only", "A and B"];
  const cells = (k) => `${k & 1 ? "A" : "–"} ${k & 2 ? "B" : "–"}`;
  $("pieces").innerHTML = evidence.map(([h, l, r]) =>
    `<button data-body="${h}" data-left="${l}" data-right="${r}" aria-pressed="${
      h === state.body
    }" aria-label="Replay body ${h}. Left accepts ${name[l]}. Right accepts ${name[r]}.">
     <strong>Body ${h}</strong><span>Left <b>${cells(l)}</b></span><span class="${
      l === r ? "" : "different"
    }">Right <b>${cells(r)}</b></span></button>`
  ).join("");
  const changes = [];
  for (const [part, flag] of [["A", 1], ["B", 2]]) {
    for (const gain of [false, true]) {
      const which = evidence.filter(([, a, b]) => !!(a & flag) !== gain && !!(b & flag) === gain).map(([h]) =>
        h
      );
      if (which.length) changes.push(`${part} ${gain ? "gained" : "lost"} on ${which.join(", ")}`);
    }
  }
  show(
    "pieceDelta",
    changes.length
      ? "Left → right · " + changes.join("   /   ")
      : "Both variants declare the same pieces on each body.",
  );
  if (old !== undefined) {
    $("pieces").querySelector(`button[data-body="${old}"]`).focus({ preventScroll: true });
  }
}
function evaluateResults(p) {
  const [x, y] = slots.map((s) => s.data), sx = results(x), sy = results(y);
  comparePieces(x, y);
  const tx = x.before[code(x)], ty = y.before[code(y)];
  const same = x.bands[0].every((v, j) => v === y.bands[0][j]);
  const wording = !same
    ? "The current blank changes"
    : tx.first !== ty.first
    ? "The opening changes"
    : !sameTree(tx, ty)
    ? "A later branch changes"
    : code(x) !== code(y)
    ? "New message, same A plan"
    : "The A plan stays fixed";
  show("exposure", wording);
  const equivalent = sameProblem(x, y);
  $("relationship").dataset.same = Number(equivalent);
  const sameLower = x.limits.every((_, j) => x.bands[1][2 * j] === y.bands[1][2 * j]);
  const sameE = x.limits.every((v, j) => v === y.limits[j]);
  const why = equivalent
    ? "same requirements and contact limits"
    : sameLower
    ? "different contact limits"
    : sameE
    ? "different requirements, same contact limits"
    : "different requirements and contact limits";
  show("relationship", `B, left versus right · ${why}.`);
  const a = results(p), earned = a.earned[state.body];
  const describe = (s, t) => `${t.first ? "#" + t.first : "Stop"} earns ${s.a} on A and ${s.b} on B.`;
  show("diagnosis", `Left ${describe(sx, tx)} Right ${describe(sy, ty)}`);
  $("current").dataset.total = earned;
  show(
    "current",
    `Body ${state.body} earns ${earned}/2. Across eight bodies, ${a.both} earn both pieces. ${a.passes} of 16 pass inspection.`,
  );
  const f = viewOf(p);
  const source = state.reduced ? "Effective limits" : "Drawing limits";
  show("forecastInput", source);
  show("joint", `Learned ${bits(f.student)} · Joint model, seed 11.`);
  const how = f.regions === 1
    ? `${f.count} nearest fitting ${f.count === 1 ? "example" : "examples"} at distance ${f.distance}`
    : f.regions === 2
    ? "exact B values for both orders projected to a fitted message"
    : `${f.regions} patches, exact zero with two actions`;
  show("geometry", `Geometry ${bits(f.geometry)} · ${how}.`);
  const plan = p.before[code(p)];
  const later = plan.branches.map(([reading, , next]) => `${reading} → ${next || "stop"}`).join(", ");
  show(
    "tree",
    plan.first ? `A opens with ${plan.first}. Reading → next request · ${later}.` : "A stops immediately.",
  );
  const old = $("matrix").querySelector("button:focus")?.dataset.pick;
  const table = policies.map((k) => {
    const cell = (q) => {
      const s = q.scores[k], chosen = k === code(q);
      return `<td data-total="${s.total}" class="${
        chosen ? "used" : ""
      }"><span>${s.a} + ${s.b}</span> <b>${s.total}</b>${
        chosen ? '<i aria-label="Selected">✓</i>' : ""
      }</td>`;
    };
    return `<tr data-code="${k}"><th scope="row"><button data-pick="${k}" aria-label="${
      k === 8 ? "Choose full advance" : "Pin " + bits(k)
    }">${bits(k)}</button></th>${cell(x)}${cell(y)}</tr>`;
  }).join("");
  $("matrix").innerHTML =
    `<table><thead><tr><th>Message</th><th>Left · A + B</th><th>Right · A + B</th></tr></thead><tbody>${table}</tbody></table>`;
  if (old !== undefined) {
    $("matrix").querySelector(`button[data-pick="${old}"]`).focus({ preventScroll: true });
  }
}
function position(phase) {
  change({ ...state, phase }, false);
}
function setMode(mode, pin = state.pin) {
  change({ ...state, mode, pin });
}
function revise(job) {
  if ($("live").contains(document.activeElement)) {
    restoreSite = (numericKey(request(job)) << 9n) + (BigInt(state.side) << 8n) + BigInt(state.bSite);
  }
  lastSite = undefined;
  const jobs = state.jobs.slice();
  jobs[state.side] = job;
  change({ ...state, jobs });
}
function apply(value) {
  const i = state.bSite, p = current(), job = state.jobs[state.side];
  if (!p) return;
  const lo = p.bands[1][2 * i];
  if (!range(value, lo, 16)) {
    show("editError", `Use a whole number from ${lo} to 16.`);
    return;
  }
  const edits = editsOf(job).filter(([site]) => site !== i);
  if (value !== p.original[i]) edits.push([i, value]);
  if (edits.length > 2) {
    show("editError", "Clear one of the two edits first.");
    return;
  }
  edits.sort((a, b) => a[0] - b[0]);
  revise([...job.slice(0, 2), ...edits.flat(), 255, 0, 255, 0].slice(0, 6));
}

function install() {
  scenarios.forEach((s, i) => $("scene").add(new Option(`${String(i + 1).padStart(2, "0")}   ${s[0]}`, i)));
  active.forEach((k) => $("pin").add(new Option("Pin " + bits(k), k)));
  bodies.forEach((h) => $("body").add(new Option("Body " + h, h)));
  $("help").onclick = () => $("guide").showModal();
  $("dismiss").onclick = () => $("guide").close();
  const chooseScene = (i) => {
    clearDraft();
    change(preset(i));
  };
  $("reset").onclick = () => chooseScene(state.scene);
  $("scene").onchange = (event) => chooseScene(Number(event.target.value));
  $("custom").onclick = () => {
    $("jobs").hidden = !$("jobs").hidden;
    $("custom").setAttribute("aria-expanded", !$("jobs").hidden);
    fillJobs();
    if (!$("jobs").hidden) $("aNum").focus();
  };
  $("load").onclick = () => {
    const a = integer($("aNum")), b = integer($("bNum"));
    if (!firstJob(a) || !secondJob(b)) {
      show("jobError", "Select a valid A and B number from the ranges above.");
      return;
    }
    show("jobError", "");
    $("jobs").hidden = true;
    $("custom").setAttribute("aria-expanded", "false");
    $("custom").focus();
    revise([a, b, 255, 0, 255, 0]);
  };
  for (const i of [0, 1]) {
    $(selector(i)).onclick = () => {
      change({ ...state, side: i });
    };
    installGrid(i);
  }
  for (const b of document.querySelectorAll("[data-mode]")) b.onclick = () => setMode(Number(b.dataset.mode));
  $("pin").onchange = (event) => {
    const pin = Number(event.target.value);
    if (active.includes(pin)) setMode(3, pin);
    else setMode(0);
  };
  $("raw").onclick = () => change({ ...state, reduced: 0 });
  $("effective").onclick = () => change({ ...state, reduced: 1 });
  $("body").onchange = (event) => change({ ...state, body: Number(event.target.value) });
  $("actual").onclick = () => change({ ...state, actual: 1 - state.actual });
  $("pieces").onclick = (event) => {
    const button = event.target.closest("button[data-body]");
    if (button) change({ ...state, body: Number(button.dataset.body) });
  };
  $("matrix").onclick = (event) => {
    const button = event.target.closest("[data-pick]");
    if (button) {
      const k = Number(button.dataset.pick);
      if (k === 8) setMode(2);
      else setMode(3, k);
    }
  };
  $("rewind").onclick = () => position(0);
  $("back").onclick = () => {
    const base = state.phase < 6 ? 0 : 6;
    if (state.phase === base + 4) {
      const n = alternative(current())[base / 6].trials[state.body].steps.length;
      position(Math.max(0, base + 2 * n - 1));
    } else position(Math.max(0, state.phase - 1));
  };
  $("next").onclick = () => position(Math.min(11, state.phase + 1));
  $("jumpB").onclick = () => position(6);
  $("end").onclick = () => position(11);
  $("set").onclick = () => apply(integer($("limit")));
  $("limit").onkeydown = (e) => {
    if (e.key === "Enter") apply(integer($("limit")));
  };
  $("undo").onclick = () => apply(current().original[state.bSite]);
  $("clear").onclick = () => revise([...state.jobs[state.side].slice(0, 2), 255, 0, 255, 0]);
  window.addEventListener("hashchange", restore);
  restore();
}
install();
