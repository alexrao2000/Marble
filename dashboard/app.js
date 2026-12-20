const $ = (id) => document.getElementById(id);
const number = new Intl.NumberFormat();
const day = (date) => new Date(date).toISOString().slice(0, 10);
const dateTitle = (value) =>
  new Date(value + "T12:00:00Z").toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
const labels = {
  claude: "Claude Code",
  codex: "Codex",
  helped: "Helped",
  "did-not-help": "Did Not Help",
  inconclusive: "Inconclusive",
  recurred: "Recurred",
  pending: "Pending",
};
let data = null,
  selectedDay = null;
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== null && text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function clear(el) {
  el.replaceChildren();
}
function empty(el, message) {
  el.append(node("p", message, "empty"));
}
function median(values) {
  const sorted = values.filter(Number.isFinite).sort((a, b) => a - b);
  const i = Math.floor(sorted.length / 2);
  return sorted.length
    ? sorted.length % 2
      ? sorted[i]
      : (sorted[i - 1] + sorted[i]) / 2
    : null;
}
function pretty(value, suffix = "") {
  return value == null
    ? "—"
    : number.format(Math.round(value * 10) / 10) + suffix;
}
function startDay() {
  const selected = $("period").value;
  if (selected === "all") {
    const dates = [
      ...data.sessions.map((s) => s.started),
      ...data.changes.map((c) => c.date),
    ]
      .filter(Boolean)
      .sort();
    return dates.length ? day(dates[0]) : day(Date.now());
  }
  return day(Date.now() - (Number(selected) - 1) * 86400000);
}
function metric(label, value, note) {
  const el = node("div", null, "metric");
  el.append(
    node("span", label, "label"),
    node("strong", value),
    node("small", note),
  );
  $("metrics").append(el);
}
function list(container, rows) {
  clear(container);
  if (!rows.length) return empty(container, "No matching records.");
  rows.forEach(([title, value, sub]) => {
    const item = node("div", null, "list-row"),
      name = node("span", title);
    if (sub) name.append(node("small", sub, "sub"));
    item.append(name, node("strong", value));
    container.append(item);
  });
}
function renderChart(rows, from) {
  clear($("chart"));
  const map = new Map(),
    end = day(Date.now());
  for (
    let at = Date.parse(from + "T00:00:00Z");
    at <= Date.parse(end + "T00:00:00Z");
    at += 86400000
  )
    map.set(day(at), [0, 0]);
  rows.forEach((s) => {
    const entry = map.get(day(s.started));
    if (entry) entry[s.lookups > 0 ? 0 : 1]++;
  });
  if (!map.size) return empty($("chart"), "No dates in scope.");
  const max = Math.max(1, ...Array.from(map.values(), (v) => v[0] + v[1]));
  const update = (date, counts) => {
    selectedDay = date;
    document.querySelectorAll(".bar").forEach((b) => {
      b.classList.toggle("selected", b.dataset.day === date);
      b.setAttribute("aria-pressed", String(b.dataset.day === date));
    });
    $("day-detail").textContent =
      `${dateTitle(date)} · ${counts[0] + counts[1]} ordinary sessions · ${counts[0]} with a recorded lookup`;
  };
  for (const [date, counts] of map) {
    const btn = node("button", null, "bar ds-focus");
    btn.dataset.day = date;
    btn.type = "button";
    btn.title = `${date}: ${counts[0] + counts[1]} sessions, ${counts[0]} with lookup`;
    btn.setAttribute("aria-label", btn.title);
    btn.setAttribute("aria-pressed", "false");
    const other = node("span", null, "seg other"),
      lookup = node("span", null, "seg retrieved");
    other.style.height = `${(counts[1] / max) * 100}%`;
    lookup.style.height = `${(counts[0] / max) * 100}%`;
    btn.append(other, lookup);
    btn.addEventListener("click", () => update(date, counts));
    $("chart").append(btn);
  }
  if (selectedDay && map.has(selectedDay))
    update(selectedDay, map.get(selectedDay));
  else
    $("day-detail").textContent =
      `${dateTitle(from)} – ${dateTitle(end)} · Scale: 0–${max} sessions/day · Select a day.`;
}
function renderIndexes() {
  clear($("indexes"));
  if (!data.indexes.length) return empty($("indexes"), "No indexes found.");
  for (const idx of data.indexes) {
    const row = node("div", null, "index-row"),
      top = node("div", null, "rowtop"),
      ratio = Math.max(idx.bytes / 25600, idx.lines / 200),
      meter = node("div", null, `meter${ratio >= 0.8 ? " warn" : ""}`),
      fill = node("span");
    top.append(
      node("span", idx.path),
      node("strong", `${pretty(idx.bytes / 1024, " KB")} / ${idx.lines} lines`),
    );
    fill.style.width = `${Math.min(100, ratio * 100)}%`;
    meter.append(fill);
    row.append(top, meter);
    $("indexes").append(row);
  }
}
function renderChanges(from) {
  const changes = data.changes
    .filter((c) => c.date >= from)
    .sort((a, b) => b.date.localeCompare(a.date));
  const results = [
    "helped",
    "did-not-help",
    "inconclusive",
    "recurred",
    "pending",
  ];
  const counts = Object.fromEntries(results.map((r) => [r, 0]));
  const latest = (c) => c.checks.at(-1)?.result || "pending";
  changes.forEach((c) => counts[latest(c)]++);
  clear($("outcomes"));
  results.forEach((r) => {
    const button = node(
      "button",
      null,
      `outcome ${r} ${$("outcome").value === r ? "selected" : ""}`,
    );
    button.setAttribute("aria-pressed", String($("outcome").value === r));
    button.append(
      node("i", null, "dot"),
      node("span", labels[r]),
      node("b", counts[r]),
    );
    button.addEventListener("click", () => {
      $("outcome").value = $("outcome").value === r ? "all" : r;
      renderChanges(from);
    });
    $("outcomes").append(button);
  });
  clear($("changes"));
  const matching = changes.filter(
    (c) => $("outcome").value === "all" || latest(c) === $("outcome").value,
  );
  if (!matching.length)
    return empty(
      $("changes"),
      "No evaluation changes match this period and outcome.",
    );
  matching.forEach((c) => {
    const item = node("details"),
      summary = node("summary"),
      status = node("span", labels[latest(c)], "status " + latest(c));
    summary.append(
      node("span", c.date, "date"),
      node("span", c.why, "title"),
      status,
    );
    const detail = node("div", null, "change-detail");
    detail.append(
      node("p", `Criterion — ${c.criterion}`),
      node("p", `Origin — ${c.origin}`),
    );
    for (const check of c.checks) {
      const box = node("div", null, "check");
      box.append(
        node("b", `${check.date} · ${labels[check.result]}`),
        node("p", check.evidence),
      );
      if (check.before) box.append(node("p", `Before — ${check.before}`));
      if (check.after) box.append(node("p", `After — ${check.after}`));
      detail.append(box);
    }
    item.append(summary, detail);
    $("changes").append(item);
  });
}
function render() {
  if (!data) return;
  const from = startDay(),
    agent = $("agent").value,
    rows = data.sessions.filter(
      (s) =>
        s.started &&
        day(s.started) >= from &&
        (agent === "all" || s.agent === agent),
    ),
    ordinary = rows.filter((s) => !s.maintenance),
    used = ordinary.filter((s) => s.lookups > 0);
  clear($("metrics"));
  metric(
    "Ordinary Sessions",
    number.format(ordinary.length),
    `${rows.length - ordinary.length} maintenance sessions excluded`,
  );
  metric(
    "Sessions With Lookups",
    ordinary.length ? pretty((used.length / ordinary.length) * 100, "%") : "—",
    `${used.length} of ${ordinary.length} sessions`,
  );
  metric(
    "Median Lookup Time",
    pretty(median(used.map((s) => s.lookup_seconds)), " s"),
    "Recorded lookup timing",
  );
  metric(
    "Median Peak Context",
    pretty(median(ordinary.map((s) => s.peak_context_tokens))),
    "Tokens where reported",
  );
  $("scope").textContent =
    `${dateTitle(from)} onward · ${agent === "all" ? "All agents" : labels[agent]} · Timing methods differ between agent adapters`;
  renderChart(ordinary, from);
  renderIndexes();
  const opened = {},
    models = {};
  ordinary.forEach((s) => {
    Object.entries(s.opened || {}).forEach(
      ([key]) => (opened[key] = (opened[key] || 0) + 1),
    );
    const model = `${labels[s.agent] || s.agent} · ${s.model || "Unknown"}`;
    const row = models[model] || [0, 0];
    row[0]++;
    if (s.lookups > 0) row[1]++;
    models[model] = row;
  });
  list(
    $("entries"),
    Object.entries(opened)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8)
      .map(([key, n]) => [key, `${n} sessions`]),
  );
  list(
    $("models"),
    Object.entries(models)
      .sort((a, b) => b[1][0] - a[1][0])
      .map(([key, v]) => [key, `${v[1]}/${v[0]}`, "With lookup / sessions"]),
  );
  renderChanges(from);
}
async function refresh() {
  const btn = $("refresh");
  btn.disabled = true;
  try {
    const response = await fetch("/api/metrics");
    if (!response.ok) throw Error("Could not read local metrics.");
    data = await response.json();
    $("updated").textContent =
      `${data.personal ? "Personal working copy" : "Public harness snapshot"} · Updated ${new Date(data.generated).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })}`;
    $("error").hidden = true;
    render();
  } catch (error) {
    $("error").textContent = error.message;
    $("error").hidden = false;
  } finally {
    btn.disabled = false;
  }
}
$("period").addEventListener("change", () => {
  selectedDay = null;
  render();
});
$("agent").addEventListener("change", () => {
  selectedDay = null;
  render();
});
$("outcome").addEventListener("change", () => {
  if (data) renderChanges(startDay());
});
$("refresh").addEventListener("click", refresh);
refresh();
