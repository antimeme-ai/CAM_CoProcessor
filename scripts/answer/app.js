// A candidate depth is scoped to one (B, model, hypothesis, first, last,
// field). The actual body is used only after both jobs have been evaluated.
const guided = [
  ["01  A missed reading", 12052, 411, 5, 35, 82, 3, 3, 17, 3929, 7],
  ["02  A piece lost", 12052, 411, 5, 35, 82, 3, 3, 17, 3932, 1],
  ["03  A hidden pass", 249795, 111, 3, 50, 69, 0, 1, 68, 3921, 7],
  ["04  An impossible B", 10945, 111, 5, 81, 6, 0, 1, 16, 4329, 5],
  ["05  An impossible opening", 10064, 111, 7, 14, 37, 3, null, 68, 3929, 7],
];
let book, commands, workerURL, turn = 0, s, inputs, validState;
const menuSlot = {}, jobSlot = {};
const optionList = (id, rows) => $(id).replaceChildren(...rows.map(([n, label]) => new Option(label, String(n))));
const exampleState = n => {
  const [,b,model,hypothesis,first,last,field,value,prior,a,body] = guided[n];
  return { example:n, b, model, hypothesis, first, last, field, value, prior, a, body, map:0 };
};
function fillControls() {
  optionList("example", guided.map(([label], j) => [j, label]));
  optionList("b", Array.from(book.jobs.values(), b => [b.id, String(b.id)]));
  optionList("a", book.first.map(a => [a, String(a)]));
  optionList("model", book.methods.map(k => [k, modelName(k) + (k === 11 ? "" : " · 11")]));
  for (const id of ["body", "hypothesis"]) optionList(id, bodies.map(h => [h, "Body "+h]));
  const choices = Array.from({ length: 112 }, (_,j) =>
    [j + 1, `${j+1} · P${slotOf(j+1)+1} / D${depthOf(j+1)}`]);
  for (const id of ["first", "last"]) optionList(id, choices);
  optionList("prior", masks.map(m => [m, `${m} · ${list(m)}`]));
  $("example").disabled = $("reset").disabled = false;
  $("experiment").hidden = false;
}
function statusAs(key, label) {
  document.documentElement.dataset.ready = key;
  show("status", label);
}
function cancel(slot) {
  if (slot.worker) slot.worker.terminate();
  slot.worker = null;
  slot.ticket = ++turn;
  slot.key = slot.result = null;
}
function problem(message) {
  cancel(menuSlot); cancel(jobSlot);
  $("results").hidden = $("pending").hidden = $("editor").hidden = true;
  $("warning").hidden = false;
  show("category", ""); show("change", "");
  show("problem", message);
  statusAs("error", "Paused");
  if (document.activeElement?.closest("#editor,#results") || $("warning").getBoundingClientRect().bottom < 0) $("retry").focus();
}
function redraw() {
  const { b, models, records } = inputs;
  if (!menuSlot.result || !jobSlot.result) {
    $("results").hidden = true;
    $("pending").hidden = false;
    show("waiting", !jobSlot.result ? "Solving both jobs on all eight bodies…" : "Checking the two forecasts…");
    statusAs("working", "Computing");
    return;
  }
  display(book, s, b, models, records, menuSlot.result, jobSlot.result);
  $("results").hidden = false;
  $("pending").hidden = true;
  statusAs("yes", "Local · ready");
}
function submit(slot, key, input, binary, verify, name) {
  if (key === slot.key) return;
  cancel(slot);
  const number = slot.ticket, worker = new Worker(workerURL);
  slot.worker = worker;
  slot.key = key;
  const current = () => slot.ticket === number && slot.worker === worker;
  const fail = () => {
    if (current()) problem(name+" failed. No outcomes are available for this selection.");
  };
  worker.onerror = event => { event.preventDefault(); fail(); };
  worker.onmessageerror = fail;
  worker.onmessage = ({ data }) => {
    if (!current()) return;
    if (!Array.isArray(data) || data.length !== 3 || data[0] !== number || data[1] !== 0) { fail(); return; }
    try {
      slot.result = verify(data[2]);
    } catch { fail(); return; }
    worker.terminate();
    slot.worker = null;
    try { redraw(); } catch { problem("Unable to display the checked histories."); }
  };
  worker.postMessage([number, input, $(binary).textContent.trim()]);
}
function refresh(clearEdit = false) {
  try {
    $("warning").hidden = true;
    const b = book.jobs.get(s.b);
    requireValid(b && book.first.includes(s.a) && masks.includes(s.prior) && bodies.includes(s.body));
    const q = preview(book, b, s.model), calibrated = preview(book, b, 11);
    const { hypothesis:h, first:i, last:j, field:f } = s;
    if (s.value === null || clearEdit) s.value = lastRecord(q, h, i, j)[f];
    if (s.site === undefined) s.site = b.paths[slotOf(j)][1];
    const changed = vary(q, h, i, j, f, s.value), models = [q, changed, calibrated];
    const records = [q, changed].map(a=>examine(b,a,calibrated,h,i,j));
    inputs = { b, models, records };
    for (const id of ["example","a","b","model","hypothesis","body","prior","first","last"]) $(id).value=s[id];
    editor(s, b, records, clearEdit, models[2]);
    validState = { ...s };
    $("editor").hidden = false;

    const key = [s.model,h,i,j,f,s.value].reduce((n,v,k)=>n*[512,9,113,113,4,17][k]+v,s.b);
    requireValid(Number.isSafeInteger(key));
    if (menuSlot.key !== key) {
      submit(menuSlot, key, menuRequest(q, changed), "menuBinary",
        raw => checkedPlans(book,[q,changed],raw,b.issued.get(s.model)), "The forecast calculation");
    }
    const work = b.id * 8192 + s.a;
    if (jobSlot.key !== work) {
      const ask = physicalRequest(s.a,b);
      submit(jobSlot, work, ask, "physicalBinary", raw => {
        const trial = decodePaired(ask,raw,b.full);
        checkCommands(ask,trial,commands);
        return trial;
      }, "The physical trial");
    }
    redraw();
  } catch {
    if (validState) s = { ...validState };
    problem("This combination of inputs could not be verified. Try the last valid selection again.");
  }
}
function selectExample(n) {
  if (!range(n, 0, guided.length - 1)) { problem("Unknown example."); return; }
  s = exampleState(n);
  refresh();
}
function moveSite(i) {
  if (!inputs || !range(i,0,224)) return;
  s.site = i;
  drawReference(inputs.b, inputs.records[0], s);
}
function listen() {
  $("guideButton").onclick = () => $("guide").showModal();
  $("close").onclick = () => $("guide").close();
  $("example").onchange = e => selectExample(e.target.selectedIndex);
  $("reset").onclick = () => selectExample(s.example);
  $("retry").onclick = () => book && s ? refresh() : load();
  $("restart").onclick = () => {
    cancel(menuSlot); cancel(jobSlot);
    refresh();
  };
  const number = e => e.target.value === "" ? NaN : Number(e.target.value);
  for (const id of ["a","body","prior","b","model","hypothesis","first","last"]) {
    $(id).onchange = e => {
      const reset = !["a","body","prior"].includes(id);
      if (reset) s.site = undefined;
      s[id] = number(e);
      refresh(reset);
    };
  }
  for (let j = 0; j < 4; ++j) $("field"+j).onclick = () => {
    if (s.field !== j) { s.field=j; refresh(true); }
  };
  $("depth").oninput = e => { s.value=number(e); refresh(); };
  $("zero").onclick = () => { s.value = 0; refresh(); };
  $("restore").onclick = () => { s.value = null; refresh(); };
  $("reference").onclick = () => { s.value = inputs.records[0].trueU[s.field]; refresh(); };
  for (const [j, id] of ["overlap","early","late"].entries()) $(id).onclick = () => { s.map=j; moveSite(s.site); };
  $("drawing").onclick = e => {
    const cell = e.target.closest("[data-site]");
    if (cell) moveSite(Number(cell.dataset.site));
  };
  $("drawing").onkeydown = event => {
    const i = s.site;
    let next;
    switch (event.key) {
      case "ArrowUp": next = i - 25; break;
      case "ArrowDown": next = i + 25; break;
      case "ArrowLeft": next = i - Number(i % 25 > 0); break;
      case "ArrowRight": next = i + Number(i % 25 < 24); break;
      case "Home": next = inputs.b.paths[slotOf(s.last)][1]; break;
      default: return;
    }
    event.preventDefault();
    moveSite(next);
  };
  $("allBodies").onclick = e => {
    const choice = e.target.closest("[data-member]");
    if (choice) {
      s.body = Number(choice.dataset.member);
      refresh();
      $("allBodies").querySelector(`[data-member="${s.body}"]`)?.focus({ preventScroll:true });
    }
  };
}
async function load() {
  $("warning").hidden = true;
  $("pending").hidden = false;
  statusAs("starting", "Reading data");
  try {
    const unpack = (id, length) => {
      const node = $(id);
      const encoded = atob(node.textContent.trim());
      const bytes = new Uint8Array(encoded.length);
      for (let i=0; i<encoded.length; ++i) bytes[i] = encoded.charCodeAt(i);
      return unpackResource(bytes,node.dataset.sha,length);
    };
    const [archive, table] = await Promise.all([unpack("forecastData",22571076), unpack("commandData",640296)]);
    book = readBook(archive,table);
    commands = table;
    workerURL = URL.createObjectURL(new Blob([$("worker").textContent],{type:"text/javascript"}));
    fillControls();
    $("restart").hidden = false;
    selectExample(0);
  } catch {
    book = null;
    problem("Cannot verify the numerical release. Use the complete saved HTML file in a current browser with WebAssembly, Web Crypto and DecompressionStream.");
  }
}
listen();
load();
