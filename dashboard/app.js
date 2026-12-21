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
  selectedAccessFile = null,
  selectedAccessGroup = null,
  selectedChange = null;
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

function titleCase(value) {
  return value ? value[0].toUpperCase() + value.slice(1) : "";
}
function metadata(...values) {
  const line = node("span", null, "sub metadata-line");
  for (const value of values.filter(Boolean)) {
    line.append(typeof value === "string" ? node("span", value) : value);
  }
  return line;
}
function tooltipAnchor(anchor, text) {
  anchor.tabIndex = 0;
  anchor.classList.add("help-icon");
  const tooltip = node("span", text, "ds-tooltip");
  tooltip.setAttribute("aria-hidden", "true");
  anchor.append(tooltip);
  function positionTooltip() {
    const bounds = anchor.getBoundingClientRect();
    const tip = tooltip.getBoundingClientRect();
    const left = Math.max(8, Math.min(bounds.left + (bounds.width - tip.width) / 2,
      document.documentElement.clientWidth - tip.width - 8));
    const top = bounds.bottom + tip.height + 8 <= window.innerHeight
      ? bounds.bottom + 4 : Math.max(8, bounds.top - tip.height - 4);
    tooltip.style.left = `${left}px`;
    tooltip.style.top = `${top}px`;
  }
  anchor.addEventListener("mouseenter", positionTooltip);
  anchor.addEventListener("focus", positionTooltip);
  return anchor;
}
function helpIcon(text, glyph = "info") {
  const icon = node("span", null, "ds-icon-label");
  icon.setAttribute("role", "img");
  icon.setAttribute("aria-label", text);
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", "ds-icon");
  svg.setAttribute("viewBox", "0 0 16 16");
  svg.setAttribute("aria-hidden", "true");
  const glyphs = {
    clock: '<circle cx="8" cy="8" r="6" fill="none" stroke="currentColor"/><path d="M8 4v4l3 2" fill="none" stroke="currentColor" stroke-linecap="round"/>',
    task: '<path d="M3 2.5h10v8H7l-3 3v-3H3z" fill="none" stroke="currentColor" stroke-linejoin="round"/><path d="M5.5 5.5h5m-5 2.3h3.5" stroke="currentColor" stroke-linecap="round"/>',
    context: '<path d="m8 2 6 3.5L8 9 2 5.5 8 2zm6 6.5L8 12 2 8.5m12 3L8 15 2 11.5" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"/>',
    info: '<circle cx="8" cy="8" r="6" fill="none" stroke="currentColor"/><path d="M8 7v4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="8" cy="4.8" r=".8" fill="currentColor"/>',
  };
  svg.innerHTML = glyphs[glyph] || glyphs.info;
  icon.append(svg);
  return tooltipAnchor(icon, text);
}
function stats(container, values) {
  container.classList.add("inline-stats");
  container.replaceChildren(...values.map(([label, value]) => {
    const item = node("span", null, "inline-stat");
    item.append(node("strong", value), node("span", label));
    return item;
  }));
}
for (const anchor of document.querySelectorAll("[data-help]")) {
  anchor.replaceWith(helpIcon(anchor.dataset.help));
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
function metric(label, value, note, detail, fraction) {
  const el = node("div", null, "metric");
  const amount = node("strong", value);
  if (fraction !== undefined) {
    const gauge = node("div", null, "lookup-gauge");
    gauge.style.setProperty("--coverage", `${(fraction || 0) * 100}%`);
    gauge.append(amount);
    el.classList.add("coverage-metric");
    const caption = node("div", null, "coverage-caption");
    caption.append(node("span", label, "label"), helpIcon(note));
    if (detail) caption.append(node("small", detail, "metric-component"));
    el.append(gauge, caption);
    $("metrics").append(el);
    return;
  }
  const heading = node("span", label, "label");
  heading.append(helpIcon(note));
  el.append(heading, amount);
  if (detail) el.append(node("small", detail, "metric-component"));
  $("metrics").append(el);
}
function dockSummary(kind, parts, caption) {
  const total = parts.reduce((sum, part) => sum + part.count, 0);
  $(`dock-${kind}-total`).textContent = number.format(total);
  $(`dock-${kind}-caption`).textContent = caption;
  const meter = $(`dock-${kind}-meter`);
  meter.replaceChildren(...parts.filter((part) => part.count).map((part) => {
    const segment = node("span", null, part.tone);
    segment.style.flexGrow = part.count;
    return segment;
  }));
}
function showView(view) {
  for (const button of document.querySelectorAll("[data-view]")) {
    const active = button.dataset.view === view;
    button.setAttribute("aria-pressed", String(active));
    $(button.getAttribute("aria-controls")).hidden = !active;
  }
}
function showLens(lens) {
  for (const button of document.querySelectorAll("[data-lens]")) {
    const active = button.dataset.lens === lens;
    button.setAttribute("aria-pressed", String(active));
    $(button.getAttribute("aria-controls")).hidden = !active;
  }
}
function list(container, rows) {
  clear(container);
  if (!rows.length) return empty(container, "No Matching Records");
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
  if (!map.size) return empty($("chart"), "No Dates");
  const max = Math.max(1, ...Array.from(map.values(), (v) => v[0] + v[1]));
  const update = (date, counts) => {
    selectedDay = date;
    document.querySelectorAll(".bar").forEach((b) => {
      b.classList.toggle("selected", b.dataset.day === date);
      b.setAttribute("aria-pressed", String(b.dataset.day === date));
    });
    $("day-detail").textContent =
      `${dateTitle(date)} (${number.format(counts[0])}/${number.format(counts[0]+counts[1])} With Lookup)`;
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
      `${dateTitle(from)} – ${dateTitle(end)} (0–${number.format(max)} Sessions/Day)`;
}
function renderIndexes() {
  clear($("indexes"));
  $("index-budget-summary").textContent = data.indexes.length
    ? `${pretty(Math.max(...data.indexes.map((index) => Math.max(index.bytes / 25600, index.lines / 200))) * 100, "%")} Peak Index Load`
    : "No Indexes";
  if (!data.indexes.length) return empty($("indexes"), "No Indexes");
  for (const idx of data.indexes) {
    const row = node("div", null, "index-row"),
      top = node("div", null, "rowtop"),
      ratio = Math.max(idx.bytes / 25600, idx.lines / 200),
      meter = node("div", null, `meter${ratio >= 0.8 ? " warn" : ""}`),
      fill = node("span");
    top.append(
      node("span", idx.path),
      node("strong", `${pretty(idx.bytes / 1024, " KB")} (${number.format(idx.lines)} Lines)`),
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
  dockSummary("change", results.map((result) => ({count: counts[result], tone: result})),
    `${number.format(counts.helped)} Helped   ${number.format(counts.recurred)} Recurred`);
  clear($("outcomes"));
  results.forEach((r) => {
    const button = node("button", null, `outcome ${r} ${$("outcome").value === r ? "selected" : ""}`);
    button.setAttribute("aria-pressed", String($("outcome").value === r));
    button.append(node("i", null, "dot"), node("span", labels[r]), node("b", number.format(counts[r])));
    button.addEventListener("click", () => {
      $("outcome").value = $("outcome").value === r ? "all" : r;
      renderChanges(from);
      $("outcomes").querySelectorAll("button")[results.indexOf(r)].focus();
    });
    $("outcomes").append(button);
  });
  const matching = changes.filter(
    (c) => $("outcome").value === "all" || latest(c) === $("outcome").value,
  );
  if (!matching.some((c) => c.id === selectedChange)) {
    selectedChange = matching[0]?.id ?? null;
  }
  const listHost = $("changes");
  const inspector = $("change-inspector");
  clear(listHost);
  clear(inspector);
  if (!matching.length) {
    empty(listHost, "No Matching Changes");
    empty(inspector, "No Change Selected");
    return;
  }
  for (const change of matching) {
    const status = latest(change);
    const button = node("button", null, "change-row ds-focus");
    button.dataset.changeId = change.id;
    button.setAttribute("aria-pressed", String(change.id === selectedChange));
    const heading = node("span", change.why, "change-title");
    button.append(
      metadata(dateTitle(change.date), node("span", labels[status], `status ${status}`)),
      heading,
    );
    button.addEventListener("click", () => {
      selectedChange = change.id;
      renderChanges(from);
      inspector.scrollTop = 0;
      [...listHost.querySelectorAll("button")].find((item) => item.dataset.changeId === change.id)?.focus();
    });
    listHost.append(button);
  }
  const change = matching.find((item) => item.id === selectedChange);
  inspector.append(node("h3", "Change Evidence"), node("p", change.why, "evidence-title"));
  inspector.append(metadata(dateTitle(change.date), titleCase(change.origin.replaceAll("-", " ")),
    node("span", labels[latest(change)], `status ${latest(change)}`)));
  const criterion = node("div", null, "evidence-criterion");
  criterion.append(node("h4", "Criterion"), node("p", change.criterion));
  inspector.append(criterion);
  for (const check of change.checks) {
    const box = node("div", null, "check");
    box.append(
      metadata(dateTitle(check.date), node("span", labels[check.result], `status ${check.result}`)),
      node("p", check.evidence),
    );
    for (const [label, value] of [["Before", check.before], ["After", check.after]]) {
      if (!value) continue;
      const comparison = node("div", null, "check-comparison");
      comparison.append(node("h4", label), node("p", value));
      box.append(comparison);
    }
    inspector.append(box);
  }
  if (!change.checks.length) empty(inspector, "Awaiting Evidence");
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
  return `${number.format(counts["context-load"])} Loads, ${number.format(counts.read)} Reads, ${number.format(counts["shell-read"])} Shell Reads`;
}
function taskTitle(task) {
  if (task.context) return "Session Context";
  if (task.unattributed) return "Unattributed Session Access";
  return (
    task.title ||
    `${task.project || "Untitled Project"} (Turn ${task.number || "?"})`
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
function timestamp(at) {
  const time = node("time", eventTime(at), "timestamp");
  time.dateTime = at;
  return time;
}
function accessScope(from, agent) {
  const activity = $("access-activity").value;
  return (data.access || []).filter(
    (row) =>
      row.at &&
      day(row.at) >= from &&
      (agent === "all" || row.agent === agent) &&
      (activity === "all" ||
        (activity === "maintenance" ? row.maintenance === true : row.maintenance !== true)),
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
function taskGroupKey(group) {
  return group.task || `${group.context ? "context" : "unattributed"}:${group.session}`;
}
function accessGroupRole(group) {
  if (group.context) return "Session Context";
  if (group.unattributed) return "Unattributed Access";
  return group.number ? `Turn ${number.format(group.number)}` : "Task";
}
function groupMapSessions(groups) {
  const sessions = new Map();
  for (const group of groups.slice(0, 8)) {
    const key = group.session || taskGroupKey(group);
    if (!sessions.has(key)) sessions.set(key, []);
    sessions.get(key).push(group);
  }
  return [...sessions.values()].map((columns) => {
    const title = columns.find((group) => group.title)?.title ||
      columns.find((group) => group.project)?.project || "Untitled Session";
    return {title, at: columns[0].at, columns};
  });
}
function renderAccessMap(files, groups, from, agent) {
  const host = $("access-map");
  const scrollLeft = host.scrollLeft;
  const scrollTop = host.scrollTop;
  clear(host);
  const sessions = groupMapSessions(groups);
  const recent = sessions.flatMap((session) => session.columns);
  const counts = recent.map((group) => {
    const byFile = new Map();
    for (const event of group.events) {
      const key = fileKey(event);
      byFile.set(key, (byFile.get(key) || 0) + 1);
    }
    return byFile;
  });
  const matching = files.filter((file) => counts.some((column) => column.has(file.key)));
  const visible = matching.slice(0, 12);
  $("access-map-scope").textContent = recent.length
    ? `${number.format(visible.length)}/${number.format(matching.length)} Files, ${number.format(recent.length)} Task Groups`
    : "";
  if (!visible.length) {
    empty(host, "No Matching Files");
    return;
  }
  const table = node("table", null, "access-map-table");
  table.setAttribute("aria-labelledby", "access-map-heading");
  table.style.setProperty("--map-columns", recent.length);
  const fileGroup = node("colgroup");
  fileGroup.append(node("col", null, "access-map-file-col"));
  table.append(fileGroup);
  const head = node("thead");
  const sessionRow = node("tr", null, "access-map-sessions");
  const roleRow = node("tr", null, "access-map-roles");
  const columnHeaders = [];
  const fileHeader = node("th", "File", "access-map-file");
  fileHeader.scope = "col";
  fileHeader.rowSpan = 2;
  sessionRow.append(fileHeader);
  for (const [sessionIndex, session] of sessions.entries()) {
    const columnGroup = node("colgroup");
    for (const _ of session.columns) columnGroup.append(node("col", null, "access-map-data-col"));
    table.append(columnGroup);
    const heading = node("th", null, "access-map-session");
    heading.scope = "colgroup";
    heading.colSpan = session.columns.length;
    heading.id = `access-map-session-${sessionIndex}`;
    const name = node("span", null, "access-map-session-label");
    name.append(node("span", session.title, "access-map-session-name"));
    heading.append(tooltipAnchor(name, session.title), timestamp(session.at));
    sessionRow.append(heading);
    for (const [index, group] of session.columns.entries()) {
      const role = accessGroupRole(group);
      const kind = group.context ? "context" : group.unattributed ? "info" : "task";
      const column = node("th", null, "access-map-role");
      column.scope = "col";
      column.id = `${heading.id}-role-${index}`;
      column.classList.toggle("session-end", index === session.columns.length - 1);
      columnHeaders.push({session: heading.id, role: column.id,
        end: index === session.columns.length - 1});
      const description = `${role}, ${group.title || session.title}, ${eventTime(group.at)}`;
      const icon = helpIcon(description, kind);
      if (group.context || group.unattributed) {
        column.append(icon);
      } else {
        column.append(icon, node("span", role, "access-map-turn"));
        if (group.title && group.title !== session.title) {
          const alternative = node("span", group.title, "access-map-alternate-name");
          column.append(tooltipAnchor(alternative, group.title));
        }
      }
      roleRow.append(column);
    }
  }
  head.append(sessionRow, roleRow);
  const body = node("tbody");
  for (const [fileIndex, file] of visible.entries()) {
    const row = node("tr");
    const name = node("th", null, "access-map-file");
    name.scope = "row";
    name.id = `access-map-file-${fileIndex}`;
    const parts = file.path.split("/");
    const filename = parts.pop();
    const label = node("span", filename, "access-map-file-name");
    label.setAttribute("role", "group");
    label.setAttribute("aria-label", file.path);
    name.append(tooltipAnchor(label, `${file.path}\n${titleCase(file.scope)} ${titleCase(file.kind)}`));
    if (parts.length) name.append(node("span", parts.join("/") + "/", "access-map-file-directory"));
    row.append(name);
    for (const [index, group] of recent.entries()) {
      const count = counts[index].get(file.key) || 0;
      const cell = node("td");
      const column = columnHeaders[index];
      cell.classList.toggle("session-end", column.end);
      cell.setAttribute("headers", `${name.id} ${column.session} ${column.role}`);
      if (count) {
        const button = node("button", number.format(count), "access-map-cell ds-focus");
        button.type = "button";
        button.style.setProperty("--heat", String(Math.min(1, count / 5)));
        button.setAttribute("aria-pressed", String(selectedAccessFile === file.key && selectedAccessGroup === taskGroupKey(group)));
        const title = group.title || group.project || "Untitled Session";
        const amount = `${number.format(count)} access${count === 1 ? "" : "es"}`;
        button.setAttribute("aria-label", `${file.path}, ${title}, ${accessGroupRole(group)}, ${amount}`);
        button.title = `Inspect ${amount}`;
        button.addEventListener("click", () => {
          selectedAccessFile = file.key;
          selectedAccessGroup = taskGroupKey(group);
          renderAccess(from, agent);
          const detail = [...$("access-tasks").querySelectorAll("details")]
            .find((item) => item.dataset.key === taskGroupKey(group));
          if (detail) {
            detail.open = true;
            detail.querySelector("summary").focus();
          }
        });
        cell.append(button);
      } else {
        cell.append(node("span", "0", "access-map-zero"));
      }
      row.append(cell);
    }
    body.append(row);
  }
  table.append(head, body);
  host.append(table);
  host.scrollLeft = scrollLeft;
  host.scrollTop = scrollTop;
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
  if (selectedAccessFile && !files.some((file) => file.key === selectedAccessFile)) {
    selectedAccessFile = null;
    selectedAccessGroup = null;
  }
  const scopedEvents = files.flatMap((file) => file.events);
  const nativeTasks = new Set(
    rows.filter((row) => row.event === "task").map((row) => row.task),
  ).size;
  const counts = countMethods(accesses);
  dockSummary("memory", [
    {count: counts["context-load"], tone: "load"},
    {count: counts.read, tone: "read"},
    {count: counts["shell-read"], tone: "shell"},
  ], `${number.format(counts["context-load"])} Loads   ${number.format(counts.read)} Reads   ${number.format(counts["shell-read"])} Shell`);
  stats($("access-coverage"), [
    ["Turns", number.format(nativeTasks)],
    ["Files", number.format(new Set(accesses.map(fileKey)).size)],
  ]);
  clear($("access-files"));
  if (!files.length) {
    const row = node("tr");
    const message = node(
      "td",
      "No Matching Files",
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
      selectedAccessGroup = null;
      renderAccess(from, agent);
      [...$("access-files").querySelectorAll("button")]
        .find((item) => item.dataset.fileKey === file.key)
        ?.focus();
    });
    name.append(
      button,
      metadata(titleCase(file.scope), titleCase(file.kind), file.scope === "project" ? file.events[0].project : null),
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
    ? selected.path
    : "";
  const allGroups = filterTaskGroups(rows, scopedEvents);
  renderAccessMap(files, allGroups, from, agent);
  const groups = allGroups.filter((group) => {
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
    empty($("access-tasks"), "No Matching Tasks");
  for (const group of groups) {
    const item = node("details", null, "access-task");
    item.dataset.key = taskGroupKey(group);
    item.open = openTasks.has(item.dataset.key);
    const summary = node("summary"),
      heading = node("span", null, "access-task-title");
    const main = taskTitle(group);
    heading.append(
      node("strong", main),
      metadata(labels[group.agent] || group.agent, timestamp(group.at), group.maintenance ? "Maintenance" : null),
    );
    if (group.title && group.number)
      heading.append(
        metadata(group.project || "Project", `Turn ${number.format(group.number)}`),
      );
    if (group.context || group.unattributed) {
      heading.append(
        metadata(group.title, group.project),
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
      empty(detail, "No Recorded File Access");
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
          node("p", "Session Context Loads", "context-label"),
        );
        groupFiles(context).forEach((file) =>
          detail.append(
            node(
              "p",
              `${file.path} (${number.format(file.events.length)} ${file.events.length === 1 ? "Load" : "Loads"})`,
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
  let native = 0, inferred = 0, totalNative = 0, totalObserved = 0;
  for (const row of data.skills || []) {
    if (!row.at || day(row.at) < from || (agent !== "all" && row.agent !== agent))
      continue;
    if (row.method === "native-invocation") totalNative++;
    else totalObserved++;
    if (!matches(row.skill)) continue;
    const entry = entries.get(row.skill) || makeEntry();
    entries.set(row.skill, entry);
    if (row.method === "native-invocation") {
      entry.native++;
      native++;
    } else {
      entry.inferred++;
      inferred++;
    }
    const model = `${row.model || "Unknown Model"} (${labels[row.agent] || row.agent})`;
    entry.models.set(model, (entry.models.get(model) || 0) + 1);
    const modelCounts = models.get(model) || { native: 0, inferred: 0, total: 0 };
    modelCounts[row.method === "native-invocation" ? "native" : "inferred"]++;
    modelCounts.total++;
    models.set(model, modelCounts);
  }
  dockSummary("skill", [{count: totalNative, tone: "native"}, {count: totalObserved, tone: "observed"}],
    `${number.format(totalNative)} Native   ${number.format(totalObserved)} Observed`);
  stats($("skill-summary"), [["Total", number.format(native + inferred)], ["Native", number.format(native)], ["Observed", number.format(inferred)]]);
  clear($("skill-rows"));
  const sortCounts = (a, b) => b[1] - a[1] || a[0].localeCompare(b[0]);
  const ordered = [...entries].sort((a, b) =>
    (b[1].native + b[1].inferred) - (a[1].native + a[1].inferred) || a[0].localeCompare(b[0]));
  if (!ordered.length) {
    const row = node("tr");
    const message = node("td", "No Matching Skills", "empty");
    message.colSpan = 5;
    row.append(message);
    $("skill-rows").append(row);
  }
  for (const [skill, entry] of ordered) {
    const row = node("tr");
    const modelCell = node("td", null, "skill-model-cell");
    if (entry.models.size) {
      for (const [model, count] of [...entry.models].sort(sortCounts))
        {
        const modelRow = node("div", null, "skill-model-row");
        modelRow.append(node("span", model), node("strong", number.format(count)));
        modelCell.append(modelRow);
      }
    } else {
      modelCell.textContent = "—";
    }
    row.append(node("td", skill), node("td", number.format(entry.native + entry.inferred)),
      node("td", number.format(entry.native)), node("td", number.format(entry.inferred)), modelCell);
    $("skill-rows").append(row);
  }
  list($("skill-models"), [...models].sort((a, b) => b[1].total - a[1].total || a[0].localeCompare(b[0]))
    .map(([model, counts]) => [model, number.format(counts.total),
      `${number.format(counts.native)} Native, ${number.format(counts.inferred)} Observed`]));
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
    "Sessions With Lookups",
    ordinary.length ? pretty((used.length / ordinary.length) * 100, "%") : "—",
    `${number.format(rows.length - ordinary.length)} maintenance sessions excluded`,
    `${number.format(used.length)} / ${number.format(ordinary.length)} Sessions`,
    ordinary.length ? used.length / ordinary.length : null,
  );
  metric(
    "Median Lookup Time",
    pretty(median(used.map((s) => s.lookup_seconds)), " s"),
    "Recorded lookup timing",
  );
  metric(
    "Median Peak Tokens",
    pretty(median(ordinary.map((s) => s.peak_context_tokens))),
    "Median peak context tokens per session, where reported",
  );
  $("scope").textContent =
    `${dateTitle(from)} – ${dateTitle(day(Date.now()))}`;
  $("scope").append(helpIcon("Timing methods differ between agent adapters."));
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
    const model = `${s.model || "Unknown Model"} (${labels[s.agent] || s.agent})`;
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
        `${number.format(totals[0])} Opens`,
        `${number.format(totals[1])} Sessions`,
      ]),
  );
  const modelHost = $("models");
  clear(modelHost);
  if (!Object.keys(models).length) empty(modelHost, "No Matching Sessions");
  for (const [name, [total, accessed]] of Object.entries(models).sort((a, b) => b[1][0] - a[1][0])) {
    const row = node("div", null, "model-signal");
    const label = tooltipAnchor(node("span", name, "model-name"), name);
    const pct = (accessed / total) * 100;
    const rail = node("span", null, "model-meter");
    const fill = node("span");
    fill.style.width = `${pct}%`;
    rail.append(fill);
    row.append(label, node("strong", pretty(pct, "%")), rail,
      node("small", `${number.format(accessed)} / ${number.format(total)} Sessions`));
    modelHost.append(row);
  }
  renderChanges(from);
}
async function refresh() {
  const btn = $("refresh");
  btn.disabled = true;
  try {
    const response = await fetch("/api/metrics");
    if (!response.ok) throw Error("Could not read local metrics.");
    data = await response.json();
    $("updated").replaceChildren(timestamp(data.generated));
    $("updated").prepend(helpIcon(data.personal ? "Last refreshed, personal working copy (UTC)" : "Last refreshed, public harness snapshot (UTC)", "clock"));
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
for (const id of ["access-activity", "access-kind", "access-search"]) {
  $(id).addEventListener(id === "access-search" ? "input" : "change", () => {
    if (data) renderAccess(startDay(), $("agent").value);
  });
}
$("clear-access-file").addEventListener("click", () => {
  const previous = selectedAccessFile;
  selectedAccessFile = null;
  selectedAccessGroup = null;
  if (data) renderAccess(startDay(), $("agent").value);
  const button = [...$("access-files").querySelectorAll("button")].find(
    (item) => item.dataset.fileKey === previous,
  );
  if (button && !$("files-view").hidden) button.focus();
  else $("access-search").focus();
});
$("skill-search").addEventListener("input", () => {
  if (data) renderSkills(startDay(), $("agent").value);
});
const viewDestinations = {memory: "#access-heading", skills: "#skill-heading", improvements: "#evidence-heading"};
for (const button of document.querySelectorAll("[data-view]")) {
  button.addEventListener("click", () => {
    showView(button.dataset.view);
    history.replaceState(null, "", viewDestinations[button.dataset.view]);
    if (window.matchMedia("(max-width: 820px)").matches) {
      $(button.getAttribute("aria-controls")).querySelector("h2").scrollIntoView({block: "start"});
    }
  });
}
for (const button of document.querySelectorAll("[data-lens]")) {
  button.addEventListener("click", () => showLens(button.dataset.lens));
}
function restoreDestination() {
  const view = {"#skill-heading": "skills", "#evidence-heading": "improvements",
    "#access-heading": "memory", "#access-map-heading": "memory"}[location.hash];
  if (view) showView(view);
  if (location.hash === "#access-map-heading") showLens("map");
}
window.addEventListener("hashchange", restoreDestination);
restoreDestination();
$("refresh").addEventListener("click", refresh);
refresh();
