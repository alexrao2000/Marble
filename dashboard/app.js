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
  selectedDay = null,
  selectedAccessFile = null;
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
      ...(data.access || []).map((event) => event.at),
      ...(data.skills || []).map((event) => event.at),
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
function fileKey(event) {
  return `${event.scope}:${event.path}`;
}
function countMethods(rows) {
  const counts = { "context-load": 0, read: 0, "shell-read": 0 };
  rows.forEach((row) => {
    if (row.method in counts) counts[row.method]++;
  });
  return counts;
}
function accessText(rows) {
  const counts = countMethods(rows);
  return `${counts["context-load"]} loads · ${counts.read} reads · ${counts["shell-read"]} shell`;
}
function taskTitle(task) {
  if (task.context) return "Session Context";
  if (task.unattributed) return "Unattributed Session Access";
  return (
    task.title ||
    `${task.project || "Untitled project"} · Turn ${task.number || "?"}`
  );
}
function eventTime(at) {
  return (
    new Date(at).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
      timeZone: "UTC",
    }) + " UTC"
  );
}
function accessScope(from, agent) {
  return (data.access || []).filter(
    (row) =>
      row.at && day(row.at) >= from && (agent === "all" || row.agent === agent),
  );
}
function groupFiles(rows) {
  const files = new Map();
  for (const event of rows) {
    const key = fileKey(event);
    if (!files.has(key))
      files.set(key, {
        key,
        path: event.path,
        kind: event.kind,
        scope: event.scope,
        events: [],
      });
    files.get(key).events.push(event);
  }
  return [...files.values()].sort(
    (a, b) => b.events.length - a.events.length || a.path.localeCompare(b.path),
  );
}
function filterTaskGroups(rows, accesses) {
  const taskIndex = new Map(
    (data.access || [])
      .filter((row) => row.event === "task")
      .map((row) => [row.task, row]),
  );
  const sessionTitles = new Map(
    [...taskIndex.values()]
      .filter((task) => task.title)
      .map((task) => [task.session, task.title]),
  );
  const groups = new Map(
    rows
      .filter((row) => row.event === "task")
      .map((row) => [row.task, { ...row, events: [] }]),
  );
  for (const event of accesses) {
    const context = !event.task && event.method === "context-load";
    const key =
      event.task || `${context ? "context" : "unattributed"}:${event.session}`;
    if (!groups.has(key)) {
      const priorTask = taskIndex.get(event.task);
      groups.set(
        key,
        priorTask
          ? { ...priorTask, events: [] }
          : {
              ...event,
              context,
              unattributed: !event.task && !context,
              events: [],
            },
      );
    }
    const group = groups.get(key);
    group.events.push(event);
    group.title ||= event.title || sessionTitles.get(event.session);
    group.maintenance ??= event.maintenance;
  }
  return [...groups.values()].sort((a, b) => b.at.localeCompare(a.at));
}
function renderAccess(from, agent) {
  const rows = accessScope(from, agent);
  const accesses = rows.filter((row) => row.event === "access");
  const type = $("access-kind").value;
  const query = $("access-search").value.trim().toLowerCase();
  const files = groupFiles(accesses).filter(
    (file) =>
      (type === "all" || file.kind === type) &&
      (!query || file.path.toLowerCase().includes(query)),
  );
  if (
    selectedAccessFile &&
    !files.some((file) => file.key === selectedAccessFile)
  )
    selectedAccessFile = null;
  const scopedEvents = files.flatMap((file) => file.events);
  const nativeTasks = new Set(
    rows.filter((row) => row.event === "task").map((row) => row.task),
  ).size;
  $("access-coverage").textContent = rows.length
    ? `${nativeTasks} tracked turns · ${accessText(accesses)} · Native hooks`
    : "No native access events recorded for this period and agent.";
  clear($("access-files"));
  if (!files.length) {
    const row = node("tr");
    const message = node(
      "td",
      "No matching file accesses. New native events appear here as agents work.",
      "empty",
    );
    message.colSpan = 5;
    row.append(message);
    $("access-files").append(row);
  }
  for (const file of files) {
    const row = node("tr");
    const name = node("td");
    const button = node("button", file.path, "access-file ds-focus");
    button.type = "button";
    button.title = `Filter tasks by ${file.path}`;
    button.dataset.fileKey = file.key;
    button.setAttribute(
      "aria-pressed",
      String(selectedAccessFile === file.key),
    );
    row.classList.toggle("selected", selectedAccessFile === file.key);
    button.addEventListener("click", () => {
      selectedAccessFile = selectedAccessFile === file.key ? null : file.key;
      renderAccess(from, agent);
      [...$("access-files").querySelectorAll("button")]
        .find((item) => item.dataset.fileKey === file.key)
        ?.focus();
    });
    name.append(
      button,
      node(
        "small",
        `${file.scope} · ${file.kind}${file.scope === "project" && file.events[0].project ? " · " + file.events[0].project : ""}`,
        "sub",
      ),
    );
    const counts = countMethods(file.events);
    const taskCount = new Set(
      file.events.map((event) => event.task).filter(Boolean),
    ).size;
    row.append(
      name,
      node("td", number.format(counts["context-load"])),
      node("td", number.format(counts.read)),
      node("td", number.format(counts["shell-read"])),
      node("td", number.format(taskCount)),
    );
    $("access-files").append(row);
  }
  const selected = files.find((file) => file.key === selectedAccessFile);
  $("clear-access-file").hidden = !selected;
  $("task-file-filter").textContent = selected
    ? `Accessed ${selected.path} · ${selected.scope}`
    : "";
  const groups = filterTaskGroups(rows, scopedEvents).filter((group) => {
    if (selected)
      return group.events.some((event) => fileKey(event) === selected.key);
    return (type === "all" && !query) || group.events.length;
  });
  const openTasks = new Set(
    [...$("access-tasks").querySelectorAll("details[open]")].map(
      (el) => el.dataset.key,
    ),
  );
  clear($("access-tasks"));
  if (!groups.length)
    empty($("access-tasks"), "No matching tasks or session context.");
  for (const group of groups) {
    const item = node("details", null, "access-task");
    item.dataset.key =
      group.task ||
      `${group.context ? "context" : "unattributed"}:${group.session}`;
    item.open = openTasks.has(item.dataset.key);
    const summary = node("summary"),
      heading = node("span", null, "access-task-title");
    const main = taskTitle(group);
    heading.append(
      node("strong", main),
      node(
        "span",
        `${labels[group.agent] || group.agent} · ${eventTime(group.at)}${group.maintenance ? " · Maintenance" : ""}`,
        "sub",
      ),
    );
    if (group.title && group.number)
      heading.append(
        node(
          "span",
          `${group.project || "Project"} · Turn ${group.number}`,
          "sub",
        ),
      );
    if (group.context || group.unattributed) {
      heading.append(
        node(
          "span",
          [group.title, group.project].filter(Boolean).join(" · "),
          "sub",
        ),
      );
    }
    const matching = selected
      ? group.events.filter((event) => fileKey(event) === selected.key)
      : group.events;
    summary.append(
      heading,
      node(
        "span",
        `${matching.length} access${matching.length === 1 ? "" : "es"}`,
        "access-total",
      ),
    );
    const detail = node("div", null, "access-task-detail");
    if (!matching.length)
      empty(detail, "No explicit file access observed for this turn.");
    for (const file of groupFiles(matching)) {
      const row = node("div", null, "access-detail-row");
      const versions = [
        ...new Set(file.events.map((event) => event.sha256).filter(Boolean)),
      ];
      row.append(
        node("span", file.path),
        node("span", accessText(file.events), "sub"),
      );
      if (versions.length)
        row.append(
          node(
            "span",
            `Version ${versions.map((hash) => hash.slice(0, 8)).join(", ")}`,
            "sub version",
          ),
        );
      detail.append(row);
    }
    if (!group.context && !group.unattributed) {
      const context = accesses.filter(
        (row) =>
          row.session === group.session &&
          row.method === "context-load" &&
          !row.task,
      );
      if (context.length) {
        detail.append(
          node("p", "Session-level context loads", "context-label"),
        );
        groupFiles(context).forEach((file) =>
          detail.append(
            node(
              "p",
              `${file.path} · ${file.events.length} load${file.events.length === 1 ? "" : "s"}`,
              "context-file",
            ),
          ),
        );
      }
    }
    item.append(summary, detail);
    $("access-tasks").append(item);
  }
}
function renderSkills(from, agent) {
  const query = $("skill-search").value.trim().toLowerCase();
  const entries = new Map();
  const matches = (skill) => !query || skill.toLowerCase().includes(query);
  const makeEntry = () => ({ native: 0, inferred: 0, models: new Map() });
  for (const skill of data.skill_catalog || []) {
    if (matches(skill)) entries.set(skill, makeEntry());
  }
  const models = new Map();
  let native = 0, inferred = 0;
  for (const row of data.skills || []) {
    if (!row.at || day(row.at) < from || (agent !== "all" && row.agent !== agent) || !matches(row.skill))
      continue;
    const entry = entries.get(row.skill) || makeEntry();
    entries.set(row.skill, entry);
    if (row.method === "native-invocation") {
      entry.native++;
      native++;
    } else {
      entry.inferred++;
      inferred++;
    }
    const model = `${labels[row.agent] || row.agent} · ${row.model || "Unknown model"}`;
    entry.models.set(model, (entry.models.get(model) || 0) + 1);
    const modelCounts = models.get(model) || { native: 0, inferred: 0, total: 0 };
    modelCounts[row.method === "native-invocation" ? "native" : "inferred"]++;
    modelCounts.total++;
    models.set(model, modelCounts);
  }
  $("skill-summary").textContent = `${number.format(native + inferred)} recorded uses · ${number.format(native)} native invocation${native === 1 ? "" : "s"} · ${number.format(inferred)} observed`;
  clear($("skill-rows"));
  const sortCounts = (a, b) => b[1] - a[1] || a[0].localeCompare(b[0]);
  const ordered = [...entries].sort((a, b) =>
    (b[1].native + b[1].inferred) - (a[1].native + a[1].inferred) || a[0].localeCompare(b[0]));
  if (!ordered.length) {
    const row = node("tr");
    const message = node("td", "No matching skill records.", "empty");
    message.colSpan = 5;
    row.append(message);
    $("skill-rows").append(row);
  }
  for (const [skill, entry] of ordered) {
    const row = node("tr");
    const modelCell = node("td", null, "skill-model-cell");
    if (entry.models.size) {
      for (const [model, count] of [...entry.models].sort(sortCounts))
        modelCell.append(node("div", `${model} · ${number.format(count)}`));
    } else {
      modelCell.textContent = "—";
    }
    row.append(node("td", skill), node("td", number.format(entry.native + entry.inferred)),
      node("td", number.format(entry.native)), node("td", number.format(entry.inferred)), modelCell);
    $("skill-rows").append(row);
  }
  list($("skill-models"), [...models].sort((a, b) => b[1].total - a[1].total || a[0].localeCompare(b[0]))
    .map(([model, counts]) => [model, number.format(counts.total),
      `${number.format(counts.native)} native · ${number.format(counts.inferred)} observed`]));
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
  renderAccess(from, agent);
  renderSkills(from, agent);
  const opened = {},
    models = {};
  ordinary.forEach((s) => {
    if (!s.native_tracking) {
      Object.entries(s.opened || {}).forEach(([key, count]) => {
        const totals = opened[key] || [0, 0];
        totals[0] += Number(count) || 0;
        totals[1]++;
        opened[key] = totals;
      });
    }
    const model = `${labels[s.agent] || s.agent} · ${s.model || "Unknown"}`;
    const row = models[model] || [0, 0];
    row[0]++;
    if (s.lookups > 0) row[1]++;
    models[model] = row;
  });
  list(
    $("entries"),
    Object.entries(opened)
      .sort((a, b) => b[1][0] - a[1][0])
      .slice(0, 8)
      .map(([key, totals]) => [
        key,
        `${totals[0]} opens`,
        `${totals[1]} sessions`,
      ]),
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
for (const id of ["access-kind", "access-search"]) {
  $(id).addEventListener(id === "access-search" ? "input" : "change", () => {
    if (data) renderAccess(startDay(), $("agent").value);
  });
}
$("clear-access-file").addEventListener("click", () => {
  const previous = selectedAccessFile;
  selectedAccessFile = null;
  if (data) renderAccess(startDay(), $("agent").value);
  const button = [...$("access-files").querySelectorAll("button")].find(
    (item) => item.dataset.fileKey === previous,
  );
  (button || $("access-search")).focus();
});
$("skill-search").addEventListener("input", () => {
  if (data) renderSkills(startDay(), $("agent").value);
});
$("refresh").addEventListener("click", refresh);
refresh();
