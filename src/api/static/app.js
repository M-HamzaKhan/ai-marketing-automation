"use strict";

const ICONS = {
  grid: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
  inbox: "M3 13l3-8h12l3 8v6H3zM3 13h5l1.5 3h5L16 13h5",
  activity: "M3 12h4l3-8 4 16 3-8h4",
  refresh: "M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4",
  download: "M12 4v11M7.5 11l4.5 4.5 4.5-4.5M5 20h14",
  users: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3 20c0-3.3 2.7-5.5 6-5.5s6 2.2 6 5.5M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14.8c1.9.8 3 2.6 3 5.2",
  target: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 12h.01",
  clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3.5 2",
  check: "M5 12.5l4.5 4.5L19 7.5",
  cross: "M6 6l12 12M18 6L6 18",
  mail: "M3 6h18v12H3zM3 7l9 7 9-7",
  alert: "M12 4l9 16H3zM12 10v4M12 17h.01",
};
const SEGMENTS = { review_first: "Review first", review_next: "Review next", standard: "Standard", low_priority: "Low priority" };
const STATUS = { pending: ["Pending", "clock"], approved: ["Approved", "check"], rejected: ["Rejected", "cross"], success: ["Success", "check"], failed: ["Failed", "cross"] };
const WORKFLOWS = { "01_import_process": "Import and scoring", "02_ai_content": "Draft generation", "03_approval": "Approval notice", "04_reporting": "Report" };
const VIEWS = { overview: "Overview", review: "Review", activity: "Activity" };
const SVG = "http://www.w3.org/2000/svg";

const state = { campaign: new URLSearchParams(location.search).get("campaign"), summary: null, drafts: [], runs: [], filter: "all", selected: null };
let apiKey = "";
const $ = id => document.getElementById(id);
const number = value => value.toLocaleString("en-US");
const localTime = utc => new Date(utc.replace(" ", "T") + "Z").toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(apiKey && { "X-API-Key": apiKey }) };
  const response = await fetch(path, { ...options, headers });
  if (response.status === 401) {
    apiKey = prompt("API key") || "";
    if (apiKey) return api(path, options);
  }
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || response.statusText);
  return body;
}

// Text only ever goes in as text nodes: draft text comes from a model and is never treated as HTML.
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key.startsWith("on")) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children);
  return node;
}
function svg(tag, attrs = {}, ...children) {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}
const icon = name => svg("svg", { class: "i", viewBox: "0 0 24 24", "aria-hidden": "true" }, svg("path", { d: ICONS[name] }));
const pill = key => el("span", { class: `pill ${key}` }, icon(STATUS[key][1]), STATUS[key][0]);

function emptyState(title, text) {
  const art = svg("svg", { class: "art", viewBox: "0 0 150 110", "aria-hidden": "true" },
    svg("rect", { x: 28, y: 12, width: 94, height: 76, rx: 9, fill: "#eaf2fc" }),
    svg("rect", { x: 16, y: 30, width: 94, height: 68, rx: 9, fill: "#fff", stroke: "#b9d3f3", "stroke-width": 2 }),
    svg("path", { d: "M18 38l45 32 45-32", fill: "none", stroke: "#2a78d6", "stroke-width": 2.5, "stroke-linejoin": "round" }),
    svg("circle", { cx: 122, cy: 22, r: 13, fill: "#2a78d6" }),
    svg("path", { d: "M116 22l4 4 8-8", fill: "none", stroke: "#fff", "stroke-width": 2.5, "stroke-linecap": "round", "stroke-linejoin": "round" }));
  return el("div", { class: "empty" }, art, el("strong", {}, title), el("span", {}, text));
}

/* ---------- overview ---------- */

function kpi(iconName, value, label) {
  return el("div", { class: "card kpi" }, el("div", { class: "tile" }, icon(iconName)),
    el("div", {}, el("strong", {}, number(value)), el("span", { class: "label" }, label)));
}

function pipeline(summary) {
  const counts = summary.approval_counts, drafts = summary.drafts_generated;
  const scored = Object.values(summary.segment_counts).reduce((a, b) => a + b, 0);
  const steps = [
    ["Imported", `${number(summary.records_valid)} valid, ${number(summary.records_rejected)} rejected`, summary.records_valid > 0],
    ["Scored", `${number(scored)} records`, scored > 0],
    ["Drafted", `${drafts} message${drafts === 1 ? "" : "s"}`, drafts > 0],
    ["Reviewed", `${drafts - counts.pending} of ${drafts} decided`, drafts > 0 && counts.pending === 0],
  ];
  return el("div", { class: "card pipeline" }, ...steps.map(([name, detail, done], index) =>
    el("div", { class: done ? "step done" : "step" },
      el("div", { class: "mark" }, done ? icon("check") : String(index + 1)),
      el("div", {}, el("b", {}, name), el("span", { class: "sub" }, detail)))));
}

function segmentChart(summary) {
  const counts = Object.keys(SEGMENTS).map(key => summary.segment_counts[key] || 0);
  const largest = Math.max(1, ...counts), total = counts.reduce((a, b) => a + b, 0) || 1;
  const rows = Object.values(SEGMENTS).map((name, i) => {
    const fill = el("i");
    fill.style.width = `${(counts[i] / largest) * 100}%`;
    return el("div", { class: "bar-row" }, el("span", {}, name), el("div", { class: "track" }, fill),
      el("span", { class: "value" }, number(counts[i]), el("small", {}, `${((counts[i] / total) * 100).toFixed(1)}%`)));
  });
  return el("div", { class: "card pad" }, el("h2", {}, "Segments"), el("div", { class: "sub" }, "Records in each priority group"), el("div", { class: "bars" }, ...rows));
}

function niceStep(value) {
  const power = 10 ** Math.floor(Math.log10(value));
  return [1, 2, 5, 10].map(m => m * power).find(step => step >= value);
}

function showTip(text, target) {
  const tip = $("tooltip"), box = target.getBoundingClientRect();
  tip.textContent = text;
  tip.hidden = false;
  tip.style.left = `${Math.min(box.left + box.width / 2 - tip.offsetWidth / 2, innerWidth - tip.offsetWidth - 8)}px`;
  tip.style.top = `${box.top - tip.offsetHeight - 6}px`;
}
const hideTip = () => { $("tooltip").hidden = true; };

function scoreChart(summary) {
  const bins = Array.from({ length: 20 }, (_, i) => ({ from: i * 5, to: i === 19 ? 100 : i * 5 + 4, count: 0 }));
  for (const [score, count] of Object.entries(summary.score_distribution)) bins[Math.min(19, Math.floor(score / 5))].count += count;
  const width = 640, height = 250, left = 44, bottom = 28, top = 16;
  const largest = Math.max(1, ...bins.map(b => b.count));
  const step = Math.max(1, niceStep(largest / 4)), ceiling = Math.ceil(largest / step) * step;
  const slot = (width - left) / bins.length, plot = height - top - bottom;
  const y = value => top + plot - (value / ceiling) * plot;
  const chart = svg("svg", { class: "histogram", viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": "Number of records by priority score" });
  for (let value = 0; value <= ceiling; value += step) {
    chart.append(svg("line", { class: "grid", x1: left, x2: width, y1: y(value), y2: y(value) }),
      svg("text", { x: left - 8, y: y(value) + 4, "text-anchor": "end" }, number(value)));
  }
  bins.forEach((bin, i) => {
    const x = left + i * slot + 1, w = slot - 2, h = (bin.count / ceiling) * plot, r = Math.min(4, h);
    const label = `Score ${bin.from}-${bin.to}: ${number(bin.count)} records`;
    const group = svg("g", { class: "slot", tabindex: bin.count ? 0 : -1, "aria-label": label },
      svg("rect", { class: "hit", x: x - 1, y: top, width: slot, height: plot }));
    if (bin.count) group.append(svg("path", { class: "column", d: `M${x} ${top + plot}v${-(h - r)}q0 ${-r} ${r} ${-r}h${w - 2 * r}q${r} 0 ${r} ${r}v${h - r}z` }));
    for (const event of ["mouseenter", "focus"]) group.addEventListener(event, () => showTip(label, group));
    for (const event of ["mouseleave", "blur"]) group.addEventListener(event, hideTip);
    chart.append(group);
  });
  for (let score = 0; score <= 100; score += 20) {
    chart.append(svg("text", { x: left + (score / 100) * (width - left), y: height - 8, "text-anchor": score === 100 ? "end" : "middle" }, String(score)));
  }
  const table = el("details", {}, el("summary", {}, "View as table"), el("table", {},
    el("tr", {}, el("th", {}, "Score"), el("th", {}, "Records")),
    ...bins.filter(b => b.count).map(b => el("tr", {}, el("td", {}, `${b.from}-${b.to}`), el("td", {}, number(b.count))))));
  return el("div", { class: "card pad" }, el("h2", {}, "Priority scores"), el("div", { class: "sub" }, "Records by score, in steps of five"), chart, table);
}

function overview() {
  const summary = state.summary;
  return [
    el("div", { class: "kpis" },
      kpi("users", summary.records_valid, "Records"),
      kpi("target", summary.segment_counts.review_first || 0, "Top priority"),
      kpi("clock", summary.approval_counts.pending, "Awaiting review"),
      kpi("check", summary.approval_counts.approved, "Approved")),
    pipeline(summary),
    el("div", { class: "charts" }, segmentChart(summary), scoreChart(summary)),
  ];
}

/* ---------- review ---------- */

function review() {
  if (!state.drafts.length) return [el("div", { class: "card" }, emptyState("No drafts yet", "Run the draft generation workflow to fill this queue."))];
  const filtered = state.drafts.filter(d => state.filter === "all" || d.approval_status === state.filter);
  const current = filtered.find(d => d.id === state.selected) || filtered[0];
  state.selected = current ? current.id : null;

  const tabs = el("div", { class: "tabs" }, ...["all", "pending", "approved", "rejected"].map(key => {
    const count = state.drafts.filter(d => key === "all" || d.approval_status === key).length;
    const name = key === "all" ? "All" : STATUS[key][0];
    return el("button", { type: "button", "aria-pressed": key === state.filter, onclick: () => { state.filter = key; state.selected = null; render(); } }, `${name} ${count}`);
  }));
  const items = filtered.map(draft => el("button", { type: "button", class: "item", "aria-current": draft === current, onclick: () => { state.selected = draft.id; render(); } },
    el("span", { class: "top" }, el("span", { class: "name" }, SEGMENTS[draft.segment]), pill(draft.approval_status)),
    el("span", { class: "subject" }, draft.draft_subject),
    el("span", { class: "snippet" }, draft.draft_message)));
  const queue = el("div", { class: "queue" }, tabs, ...(items.length ? items : [el("div", { class: "empty" }, "Nothing here.")]));
  const reader = current ? readerPane(current) : el("div", { class: "reader" }, emptyState("All clear", "No drafts with this status."));
  return [el("div", { class: "card inbox" }, queue, reader)];
}

function readerPane(draft) {
  const actions = el("div", { class: "actions" });
  if (draft.approval_status === "pending") {
    actions.append(
      el("button", { type: "button", class: "btn reject", onclick: () => decide(draft, "rejected") }, icon("cross"), "Reject"),
      el("button", { type: "button", class: "btn approve", onclick: () => decide(draft, "approved") }, icon("check"), "Approve"));
  } else {
    actions.append(el("span", { class: "sub" }, localTime(draft.reviewed_at)), pill(draft.approval_status));
  }
  const inspector = el("aside", { class: "inspector" },
    el("section", {}, el("h4", {}, "Audience"), el("p", {}, draft.ai_summary)),
    el("section", {}, el("h4", {}, "Message angle"), el("p", {}, draft.message_angle)),
    el("section", {}, el("h4", {}, "Check before approving"),
      el("ul", { class: "checks" }, ...draft.cautions.map(text => el("li", {}, icon("alert"), el("span", {}, text))))),
    el("section", {}, el("h4", {}, "Generated"), el("p", { class: "sub" }, `${draft.model || "Unknown model"}, ${localTime(draft.created_at)}`)));
  const mail = el("div", { class: "mail" },
    el("div", { class: "mail-head" }, el("div", { class: "avatar" }, icon("mail")),
      el("div", {}, el("b", {}, "Term deposit campaign"), el("div", { class: "sub" }, `To: ${SEGMENTS[draft.segment]} segment, ${number(draft.segment_size)} records`))),
    el("h3", {}, draft.draft_subject),
    el("p", {}, draft.draft_message));
  return el("div", { class: "reader" },
    el("div", { class: "reader-head" }, el("h2", {}, SEGMENTS[draft.segment]), actions),
    el("div", { class: "reader-body" }, el("div", { class: "canvas" }, mail), inspector));
}

function decide(draft, decision) {
  const approving = decision === "approved";
  $("confirm-icon").className = `dialog-icon ${decision}`;
  $("confirm-icon").replaceChildren(icon(approving ? "check" : "cross"));
  $("confirm-title").textContent = approving ? "Approve this message?" : "Reject this message?";
  $("confirm-text").textContent = approving
    ? "It will be marked ready for use. Nothing is sent now. You cannot change this later."
    : "It will not be used. You cannot change this later.";
  const ok = $("confirm-ok");
  ok.textContent = approving ? "Approve" : "Reject";
  ok.className = approving ? "btn approve" : "btn reject solid";
  const dialog = $("confirm");
  dialog.returnValue = "cancel";
  dialog.onclose = async () => {
    if (dialog.returnValue !== "ok") return;
    let problem = "";
    try {
      await api(`/drafts/${draft.id}/approval`, { method: "PATCH", body: JSON.stringify({ decision }) });
    } catch (error) {
      problem = error.message;
    }
    await load();
    if (problem) showError(problem);
    else toast(`Message ${decision}`);
  };
  dialog.showModal();
}

/* ---------- activity ---------- */

function describe(run) {
  const text = run.detail || "";
  if (run.status === "failed") {
    if (text.includes("503")) return "The service was busy. Run the workflow again.";
    if (text.includes("422")) return "The request was refused because of invalid input or output.";
    if (text.includes("ECONNREFUSED")) return "The API was not running.";
    return text.slice(0, 160);
  }
  try {
    return Object.entries(JSON.parse(text)).map(([key, value]) => `${SEGMENTS[key] || key}: ${value}`).join(", ");
  } catch {
    return text.replace(/ at http\S+/, "").replace(/ to [A-Z]:\\.*?\.md/, "");
  }
}

function activity() {
  if (!state.runs.length) return [el("div", { class: "card" }, emptyState("No activity yet", "Workflow runs for this campaign appear here."))];
  const rows = [...state.runs].reverse().map(run => {
    const [workflow, segment] = run.workflow.split("/");
    const name = (WORKFLOWS[workflow] || workflow) + (segment ? ` · ${SEGMENTS[segment] || segment}` : "");
    return el("tr", {}, el("td", {}, pill(run.status)), el("td", {}, el("b", {}, name), el("div", { class: "sub" }, describe(run))),
      el("td", {}, localTime(run.created_at)), el("td", {}, `#${run.execution_id}`));
  });
  return [el("div", { class: "card scroll" }, el("table", {},
    el("tr", {}, el("th", {}, "Status"), el("th", {}, "Run"), el("th", {}, "Time"), el("th", {}, "Execution")), ...rows))];
}

/* ---------- shell ---------- */

const currentView = () => (location.hash.slice(1) in VIEWS ? location.hash.slice(1) : "overview");

function render() {
  const view = currentView();
  hideTip();
  $("title").textContent = VIEWS[view];
  for (const link of document.querySelectorAll("[data-view]")) {
    if (link.dataset.view === view) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (!state.summary) return;
  const pending = state.summary.approval_counts.pending;
  $("badge").textContent = pending;
  $("badge").hidden = !pending;
  $("view").replaceChildren(...{ overview, review, activity }[view]());
}

function showError(message) {
  $("error").textContent = message;
  $("error").hidden = !message;
}

let toastTimer;
function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $("toast").hidden = true; }, 3000);
}

async function load() {
  try {
    const campaigns = await api("/campaigns");
    if (!campaigns.length) {
      $("view").replaceChildren(el("div", { class: "card" }, emptyState("No campaigns yet", "Run the import workflow to add one.")));
      return;
    }
    if (!campaigns.includes(state.campaign)) state.campaign = campaigns[0];
    $("campaign").replaceChildren(...campaigns.map(id => el("option", { value: id }, id.replace("demo_campaign_", "Campaign "))));
    $("campaign").value = state.campaign;
    const base = `/campaigns/${encodeURIComponent(state.campaign)}`;
    [state.summary, state.drafts, state.runs] = await Promise.all([api(`${base}/summary`), api(`${base}/drafts`), api(`${base}/runs`)]);
    showError("");
    render();
  } catch (error) {
    showError(error.message);
  }
}

async function exportReport() {
  try {
    const result = await api(`/campaigns/${encodeURIComponent(state.campaign)}/report`, { method: "POST" });
    const link = el("a", { href: URL.createObjectURL(new Blob([result.report], { type: "text/markdown" })), download: `${result.campaign_id}.md` });
    link.click();
    URL.revokeObjectURL(link.href);
    toast("Report downloaded");
  } catch (error) {
    showError(error.message);
  }
}

for (const node of document.querySelectorAll("svg[data-icon]")) node.replaceWith(icon(node.dataset.icon));
$("campaign").onchange = event => { state.campaign = event.target.value; state.selected = null; load(); };
$("refresh").onclick = load;
$("export").onclick = exportReport;
addEventListener("hashchange", render);
render();
load();
