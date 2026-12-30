// The large drawing belongs to the calibrated hypothetical member.
// Final paid surfaces are rendered only by the evaluator below the transcript.
const palette = ["#183e3c", "#c5e1fc", "#f7b685", "#84e6bb"];
const put = (id, html) => { $(id).innerHTML = html; };
function drawReference(b, x, s) {
  const panel = $("drawing"), mode = s.map;
  const [a, z] = b.paths[slotOf(s.first)], [c, d] = b.paths[slotOf(s.last)];
  const touched = new Uint8Array(225);
  for (const i of x.before.touch) touched[i] |= 1;
  for (const i of x.after.touch) touched[i] |= 2;
  const stock = mode === 1 ? x.before.stock : x.after.stock;
  const activeSites = [];
  for (let i = 0; i < 225; i++) {
    if (b.bands[2 * i + 1] || touched[i] || s.site === i) activeSites.push(i % 25);
  }
  let left = Math.max(0, Math.min(...activeSites) - 1);
  let right = Math.min(24, Math.max(...activeSites) + 1);
  if (right - left < 15) {
    left = Math.max(0, Math.min(9, Math.floor((left + right) / 2) - 7));
    right = left + 15;
  }
  const width = (right - left + 2.45) * 32;
  const px = i => 42 + (i % 25 - left) * 32, py = i => 38 + Math.floor(i / 25) * 32;
  let elements = "";
  const text = (u, v, t, size, color, weight = 500) =>
    `<text x="${u}" y="${v}" fill="${color}" font-size="${size}" font-weight="${weight}" text-anchor="middle" dominant-baseline="central">${t}</text>`;
  for (let i = left; i <= right; i++) elements += text(px(i), 9, i, 12, "#aec9c2");
  for (let i = 0; i < 9; i++) elements += text(10, py(25 * i), i, 12, "#aec9c2");
  for (let i = 0; i < 225; i++) {
    if (i % 25 < left || i % 25 > right) continue;
    const u = px(i), v = py(i), k = mode === 1 ? touched[i] & 1 : touched[i];
    const cap = b.bands[2 * i + 1], lo = b.bands[2 * i], over = mode && stock[i] > cap;
    const fill = over ? "#ff8e88" : k ? palette[k] : cap ? "#355955" : palette[0];
    const ink = k ? "#0e322f" : "#f1f8f2";
    const tag = i === b.targets[0] ? "H" : i === b.targets[1] ? "L" : "";
    const endpoint = i === d, opening = i === z;
    let label = mode ? (stock[i] || lo ? stock[i] : "") : tag ? tag + lo : endpoint ? "R" : opening ? "1" : "";
    const rim = i === s.site ? "#fffdf2" : lo ? "#ffedaa" : "none";
    elements += `<g data-site="${i}"><rect x="${u - 15}" y="${v - 15}" width="30" height="30" rx="3"
      fill="${fill}" stroke="${rim}" stroke-width="${i === s.site ? 3 : 1.75}"/>`;
    if (endpoint && (!mode || mode === 2)) {
      elements += `<circle cx="${u}" cy="${v}" r="11.4" fill="none" stroke="${ink}" stroke-width="1.8"/>`;
    }
    if (lo) elements += `<path d="M${u - 14} ${v - 6}v-8h8Z" fill="${ink}"/>`;
    if (label !== "") elements += text(u, v, label, String(label).length > 2 ? 11 : 15, ink, 750);
    elements += "</g>";
  }
  panel.innerHTML = `<svg viewBox="0 0 ${width} 316" role="img" aria-label="${["Overlapping contact areas","Depths after the first cut","Depths after both cuts"][mode]} on drawing ${b.id}">
    ${elements}</svg>`;
  const paths = `First ${coord(a)}${a === z ? "" : " → " + coord(z)} · Second ${coord(c)}${c === d ? "" : " → " + coord(d)}`;
  show("caption", `B ${b.id} · Body ${s.hypothesis} · ${paths}`);
  for (const [j, id] of ["overlap","early","late"].entries()) $(id).setAttribute("aria-pressed", String(mode === j));
  let key = mode ? "<span>Numbers show depth</span>" :
    `<span><b>H</b> Demand ${b.needs[0]}</span><span><b>L</b> Demand ${b.needs[1]}</span>`;
  if (mode === 0) key += "<span><b>1</b> First endpoint</span><span><b>Ⓡ</b> Reading</span>";
  if (mode && stock.some((v,i) => v > b.bands[2*i+1])) key += "<span>Red exceeds a limit</span>";
  put("key", (mode !== 1 ? ["First", "Second", "Both"] : ["First"]).map((label, j) =>
    `<span><i class="swatch s${j + 1}"></i>${label}</span>`).join("") + key);
  const i = s.site;
  $("marker").dataset.site = i;
  const info = [["Neither cut", "First cut only", "Second cut only", "Both cuts"][touched[i]]];
  if (i === z) info.push("First endpoint");
  if (i === d) info.push("Second endpoint");
  if (i === b.targets[0]) info.push("High site");
  if (i === b.targets[1]) info.push("Low site");
  put("marker", `<span><b>${i === d ? "Sample" : "Site"} ${coord(i)}</b> · band ${b.bands[2 * i]}–${b.bands[2 * i + 1]}</span>
    <span>Depth <b>0 → ${x.before.stock[i]} → ${x.after.stock[i]}</b></span>
    <span class="roles">${info.join(" · ")}</span>`);
}

function finalGrid(g, t, name) {
  const z = t.steps.length ? t.steps.at(-1).stock : fresh;
  let cells = "", deficits = [], data = [];
  for (let i = 0; i < 225; i++) {
    const low = g[i * 2], cap = g[i * 2 + 1], need = Math.max(low - z[i], 0);
    if (low || z[i] || cap) data.push(tr([coord(i), z[i], low, cap, need]));
    if (need) deficits.push(`${coord(i)} short ${need}`);
    const x = (i % 25) * 22, y = Math.floor(i / 25) * 22;
    const color = need ? "#fbcdc2" : low ? "#8de1bf" : z[i] ? "#afd3e1" : cap ? "#dee5e0" : "#f1f2ed";
    cells += `<g><title>${coord(i)} · ${z[i]} · target ${low}–${cap}${need ? " · short " + need : ""}</title>
      <rect x="${x}" y="${y}" width="20" height="20" rx="2" fill="${color}" stroke="${low ? (need ? "#b84330" : "#126053") : "none"}"/>`;
    if (z[i] || low) cells += `<text x="${x + 10}" y="${y + 14}" font-size="13" font-weight="700" fill="#152f30" text-anchor="middle">${z[i]}</text>`;
    cells += "</g>";
  }
  return `<svg class="stock" role="img" viewBox="0 0 548 196" aria-label="Final depths. ${deficits.join(", ") || "All demands met."}">${cells}</svg>
    <p class="tiny">${deficits.join(" · ") || "All required depths met"} · ${t.optional} optional depth units</p>
    <details><summary>Inspect site depths on ${name}</summary>
      <p class="tiny">Other sites are untouched and allow no removal.</p>
      ${table("Final depths on "+name, ["Site","Depth","Required","Limit","Short"],data)}</details>`;
}
