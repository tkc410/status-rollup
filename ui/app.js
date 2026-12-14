"use strict";
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
let view = "internal";
let selectedEng = null;

async function api(path) {
  const r = await fetch(path);
  const d = await r.json();
  if (!r.ok) throw new Error(d.error || `HTTP ${r.status}`);
  return d;
}

// Minimal, safe Markdown: headings, bold, inline code, and bullet lists. Everything is escaped first.
function md(src) {
  const lines = esc(src).split("\n");
  let html = "", inList = false;
  const inline = (t) => t.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+?)`/g, "<code>$1</code>");
  for (const ln of lines) {
    const li = ln.match(/^\s*[-*]\s+(.*)/) || ln.match(/^\s*\d+\.\s+(.*)/);
    if (li) { if (!inList) { html += "<ul>"; inList = true; } html += `<li>${inline(li[1])}</li>`; continue; }
    if (inList) { html += "</ul>"; inList = false; }
    if (ln.startsWith("### ")) html += `<h3>${inline(ln.slice(4))}</h3>`;
    else if (ln.startsWith("## ")) html += `<h2>${inline(ln.slice(3))}</h2>`;
    else if (ln.startsWith("# ")) html += `<h1>${inline(ln.slice(2))}</h1>`;
    else if (ln.trim()) html += `<p>${inline(ln)}</p>`;
  }
  if (inList) html += "</ul>";
  return html;
}

function ragBar(rag, total) {
  const seg = (k) => total ? `<span class="seg-${k}" style="width:${Math.round((rag[k] / total) * 100)}%"></span>` : "";
  return `<div class="ragbar">${seg("green")}${seg("yellow")}${seg("red")}</div>`;
}

function dashboard(r) {
  const p = r.portfolio;
  const counts = `<div class="ragcounts">
    <span class="pill pill-green"><span class="dot dot-green"></span>${p.rag.green} green</span>
    <span class="pill pill-yellow"><span class="dot dot-yellow"></span>${p.rag.yellow} yellow</span>
    <span class="pill pill-red"><span class="dot dot-red"></span>${p.rag.red} red</span>
  </div>`;
  const attn = r.attention.length
    ? r.attention.map((a) => `<div class="attn"><span class="dot dot-${a.status}"></span> <span class="n">${esc(a.name)}</span> <span class="c">${esc(a.customer)}</span><div class="c">${esc(a.reasons.join(", "))}</div></div>`).join("")
    : '<p class="hint">Nothing flagged — no red engagements, overdue milestones or high-severity blockers.</p>';
  const overdue = r.overdue_milestones.length
    ? `<ul>${r.overdue_milestones.map((m) => `<li><b>${esc(m.engagement)}</b> — ${esc(m.title)} <span class="c">(due ${esc(m.due)}, ${m.days_overdue}d overdue)</span></li>`).join("")}</ul>`
    : '<p class="hint">none</p>';
  return `
  <div class="card"><h3>Portfolio health — ${esc(p.health.toUpperCase())}</h3>
    ${ragBar(p.rag, p.total)}
    ${counts}
    <p class="hint" style="margin:10px 0 0">${p.total} engagement(s) · ${p.attention_count} need attention · as of ${esc(r.asof)}</p>
  </div>
  <div class="cols">
    <div class="card"><h3>Needs attention</h3>${attn}</div>
    <div class="card"><h3>Overdue milestones</h3>${overdue}</div>
  </div>`;
}

async function renderInternal() {
  $("main").innerHTML = '<div class="loading">rolling up…</div>';
  try {
    const r = await api("/api/rollup");
    const { markdown } = await api("/api/internal");
    $("main").innerHTML = dashboard(r) + `<div class="doc">${md(markdown)}</div>`;
    window.scrollTo(0, 0);
  } catch (e) {
    $("main").innerHTML = `<p style="color:var(--risk)">Could not roll up: ${esc(e.message)}</p>`;
  }
}

async function renderCustomer() {
  $("main").innerHTML = '<div class="loading">loading…</div>';
  try {
    const engs = await api("/api/engagements");
    if (!selectedEng && engs[0]) selectedEng = engs[0].id;
    const list = engs.map((e) => `<button class="eng${e.id === selectedEng ? " sel" : ""}" data-id="${esc(e.id)}">
        <span class="dot dot-${e.status}"></span>
        <span><span class="n">${esc(e.name)}</span><div class="c">${esc(e.customer)}</div>
          <div class="prog"><span style="width:${e.pct}%"></span></div></span>
        <span class="pct">${e.pct}%</span>
      </button>`).join("");
    const doc = await api(`/api/customer?id=${encodeURIComponent(selectedEng)}`);
    $("main").innerHTML = `<div class="wrap2">
      <div><div class="card"><h3>Engagements</h3>${list}</div></div>
      <div>
        <div class="safe">Customer-safe by construction: this view omits internal notes, blockers and internal risk framing. The internal tab shows the full picture.</div>
        <div class="doc">${md(doc.markdown)}</div>
      </div>
    </div>`;
    document.querySelectorAll(".eng").forEach((b) => (b.onclick = () => { selectedEng = b.dataset.id; renderCustomer(); }));
    window.scrollTo(0, 0);
  } catch (e) {
    $("main").innerHTML = `<p style="color:var(--risk)">Could not load: ${esc(e.message)}</p>`;
  }
}

function setView(v) {
  view = v;
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("sel", t.dataset.view === v));
  (v === "internal" ? renderInternal : renderCustomer)();
}

document.querySelectorAll(".tab").forEach((t) => (t.onclick = () => setView(t.dataset.view)));
setView("internal");
