// Site coordinates use the simulator's row-major layout. All displayed stock,
// touch and change sets come from the visible observer or the explicit truth view.
const gx = (i) => 26 + 20 * (i % 25);
const gy = (i) => 14 + 20 * Math.floor(i / 25);
const siteKey = (side) => side === 0 ? "aSite" : "bSite";
const which = (side) => side === 0 ? "A" : "B";
function grades(sets, i) {
  const count = sets.filter((s) => s.includes(i)).length;
  return count === 0 ? 0 : count === sets.length ? 2 : 1;
}
const witness = (i) => Math.abs(i % 25 - 4) + Math.abs(Math.floor(i / 25) - 4) <= 2;
function siteDetails(i, g, record, diffs, edited) {
  const lo = g[2 * i], hi = g[2 * i + 1];
  const zone = lo ? "Required" : !hi ? "Protected" : witness(i) ? "Witness" : "Optional";
  const delta = edited.has(i) || diffs.has(i);
  const possible = unique(record.stocks.map((stock) => stock[i]));
  const foot = grades(record.feet, i), change = grades(record.changed, i);
  const sample = record.action?.end === i;
  const label = [zone, `goal ${lo}–${hi}`, `depth ${possible.join(" or ")}`];
  if (delta) label.push(edited.has(i) ? "edited limit" : "different limits");
  if (foot) label.push(foot === 2 ? "in footprint" : "possibly touched");
  if (change) label.push(change === 2 ? "depth changed" : "may have changed");
  if (sample) label.push("sensor");
  return { lo, hi, zone, delta, possible, foot, change, sample, label: label.join(" · ") };
}
function picture(i, s, l, selected) {
  const { lo, hi, zone, delta, possible, foot, change, sample, label } = s;
  const uncertain = possible.length > 1;
  const removal = possible[0] > 0;
  let fill = lo ? "#467474" : hi ? "#335b5d" : "#193b41";
  if (zone === "Witness") fill = `url(#witness${l})`;
  if (removal) fill = "#2c967f";
  if (uncertain) fill = `url(#mixed${l})`;
  if (foot && !change && !removal && !uncertain) fill = foot === 2 ? "#317d71" : "#396364";
  let glyph = "";
  if (foot) {
    glyph += `<rect x="-9" y="-9" width="18" height="18" rx="1.5" fill="none" stroke="${
      foot === 2 ? "#8af4ca" : "#92b9b1"
    }" stroke-width="1.25" ${foot === 1 ? 'stroke-dasharray="3 3"' : ""}/>`;
  }
  if (lo) glyph += `<circle r="7.5" fill="#f3f5de"/><text y="3.5" class="digit" fill="#133d3f">${lo}</text>`;
  else if (delta) {
    glyph +=
      `<path fill="#ffc48b" d="M-8-8H6L8-6V8H-8Z"/><text y="3.5" class="digit" fill="#482c1a">${hi}</text>`;
  } else if (removal && !uncertain) {
    glyph += `<text class="digit" y="3.5" fill="#f4fff5">${possible[0]}</text>`;
  } else if (!hi) glyph += '<circle r=".95" fill="#446366"/>';
  if (delta && lo) glyph += '<path d="M1-9H9V-1Z" fill="#ffb772"/>';
  if (change) glyph += `<path d="M-8 7h${change === 2 ? 16 : 7}" stroke="#98ffda" stroke-width="2.1"/>`;
  if (s.reduced) glyph += `<path d="M-8-8h8l-8 8Z" fill="#b9afff" stroke="#382d69" stroke-width="1"/>`;
  if (s.impossible) {
    glyph +=
      `<path d="M-7 7L7-7" stroke="#731e23" stroke-width="4"/><path d="M-7 7L7-7" stroke="#ff9a94" stroke-width="2"/>`;
  }
  return `<g id="c${l}${i}" data-reduced="${Number(!!s.reduced)}" data-impossible="${
    Number(!!s.impossible)
  }" data-cell="${i}" data-possible="${possible.join(",")}" role="gridcell" aria-colindex="${
    i % 25 + 1
  }" aria-selected="${i === selected}" aria-label="${coord(i)} · ${label}" transform="translate(${gx(i)} ${
    gy(i)
  })"><rect x="-10" y="-10" width="20" height="20" fill="transparent"/><rect x="-9.35" y="-9.35" width="18.7" height="18.7" rx="1.4" fill="${fill}"/>${glyph}</g>`;
}
function pointer(a) {
  if (!a) return "";
  const x = gx(a.end), y = gy(a.end);
  const line = `M${gx(a.start)} ${gy(a.start)}L${x} ${y}`;
  return `<g pointer-events="none" aria-hidden="true">
     <path d="${line}" stroke="#092e31" stroke-width="7" stroke-linecap="round"/>
     <path d="${line}" stroke="#9dffcc" stroke-width="3" stroke-linecap="round"/>
     <g transform="translate(${x} ${y})" fill="none" stroke="#a1ffd2">
       <circle r="12" stroke="#123b3e" stroke-width="3"/><circle r="11.5" stroke-width="1.8"/>
       <path d="M0-16v7 M0 16v-7 M-16 0h7 M16 0h-7" stroke-width="1.8"/>
       <circle r="2.6" fill="#a1ffd2" stroke="#173438" stroke-width="1"/>
     </g></g>`;
}
function comparisonSites(g, other) {
  const differences = [];
  if (other) {
    for (let i = 0; i < 225; i++) {
      if (g[2 * i] !== other[2 * i] || g[2 * i + 1] !== other[2 * i + 1]) differences.push(i);
    }
  }
  return new Set(differences.length > 13 ? [] : differences);
}
function displayGrid(side, record, p, other) {
  const l = which(side), selected = state[siteKey(side)], g = p.bands[side];
  const grid = $("grid" + l), panel = $(l), action = record.action;
  const goal = state.jobs[state.side][side];
  Object.assign(panel.dataset, {
    goal,
    mask: record.mask || "",
    paid: record.paid,
    request: action?.code ?? "",
    reply: record.reply ?? "",
    possible: record.options.join(","),
  });
  show("id" + l, goal);
  let title = side ? "Preview" : "Ready";
  if (record.phase === 4) title = record.declared ? "Declared" : "No declaration";
  else if (record.phase === 5) {
    title = record.survey
      ? (record.survey[0] ? "Unfinished" : record.declared ? "Accepted" : "Pass · no declaration")
      : (record.declared ? "Declared" : "No declaration");
  } else if (action) {
    const type = action.depth === 0 ? "Probe" : witness(action.start) ? "Calibration" : "Cut";
    title = `${type} ${action.depth || ""}${record.reply !== undefined ? " → " + record.reply : ""}`;
  }
  show("action" + l, title);
  const changes = new Map(side ? editsOf(state.jobs[state.side]) : []);
  const diff = comparisonSites(g, other?.bands[side]);
  const data = Array.from({ length: 225 }, (_, i) => siteDetails(i, g, record, diff, changes));
  if (side) {
    for (const [i, s] of data.entries()) {
      s.reduced = p.effective[i] < s.hi;
      s.impossible = s.lo > p.limits[i];
      if (s.reduced) s.label += ` · effective ceiling ${p.effective[i]}`;
      if (s.impossible) s.label += " · unreachable demand";
    }
  }
  let svg = `<svg viewBox="0 0 532 208" role="presentation" xmlns="http://www.w3.org/2000/svg"><defs>
    <pattern id="witness${l}" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="5" height="5" fill="#355559"/><path stroke="#527773" stroke-width="1.5" d="M0 0V5"/>
    </pattern>
    <pattern id="mixed${l}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
      <rect width="6" height="6" fill="#245652"/><path stroke="#83e9c2" stroke-width="3" d="M0 0V6"/>
    </pattern></defs>`;
  for (let y = 0; y < 9; y++) {
    svg += `<text x="6" y="${
      gy(y * 25) + 3
    }" class="ruler" aria-hidden="true">${y}</text><g role="row" aria-rowindex="${y + 1}">`;
    for (let i = y * 25; i < (y + 1) * 25; i++) svg += picture(i, data[i], l, selected);
    svg += "</g>";
  }
  for (let x = 0; x < 25; x += 2) {
    svg += `<text x="${gx(x)}" y="201" class="ruler" aria-hidden="true">${x}</text>`;
  }
  svg += pointer(action);
  svg += `<path class="cursor" pointer-events="none" transform="translate(${gx(selected)} ${
    gy(selected)
  })" fill="none" stroke="#fefedb" stroke-width="1.8" d="M-10 -5v-5h5 M10 -5v-5h-5 M-10 5v5h5 M10 5v5h-5"/></svg>`;
  grid.innerHTML = svg;
  grid.setAttribute("aria-activedescendant", `c${l}${selected}`);
  grid.setAttribute("aria-describedby", "site" + l);
  show("spot" + l, coord(selected));
  const cell = data[selected];
  show("site" + l, cell.label);
  let caption = side ? "Limits on the next blank" : "Awaiting the first sensor reading";
  if (record.history) {
    const events = record.history.map(([c, y, m]) => `#${c} read ${y} · mask ${m}`);
    caption = events.join("   /   ") ||
      (side ? `Fresh blank · inherited mask ${record.mask}` : "Fresh blank · all eight bodies possible");
    if (record.phase >= 4 && !events.length) caption = "Stopped without acting";
  }
  show("trace" + l, caption);
}
function installGrid(side) {
  const grid = $("grid" + which(side)), key = siteKey(side);
  function point(i) {
    if (!range(i, 0, 224)) return;
    state[key] = i;
    save(false);
    render();
  }
  grid.addEventListener("click", (event) => {
    const cell = event.target.closest("[data-cell]");
    if (!cell) return;
    grid.focus({ preventScroll: true });
    point(Number(cell.dataset.cell));
  });
  grid.addEventListener("keydown", (event) => {
    const i = state[key], col = i % 25;
    let j = i;
    switch (event.key) {
      case "ArrowUp":
        if (i >= 25) j -= 25;
        break;
      case "ArrowDown":
        if (i < 200) j += 25;
        break;
      case "ArrowLeft":
        if (col > 0) j--;
        break;
      case "ArrowRight":
        if (col < 24) j++;
        break;
      case "Home":
        j = event.ctrlKey ? 0 : i - col;
        break;
      case "End":
        j = event.ctrlKey ? 224 : i + 24 - col;
        break;
      case "Enter":
        if (side) $("limit").focus();
        break;
      default:
        return;
    }
    event.preventDefault();
    if (j !== i) point(j);
  });
}
