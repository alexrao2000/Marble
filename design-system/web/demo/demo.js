import { createChatPopover } from '../chat-popover.js';
import { createChipComposer } from '../composer-chips.js';
import { createSearchableSelect } from '../searchable-select.js';
import { createGlobe } from '../globe.js';
import { createStarfield } from '../starfield.js';

const byId = id => document.getElementById(id);
const markets = [
  { label: 'São Paulo', latitude: -23.55, longitude: -46.63 },
  { label: 'London', latitude: 51.51, longitude: -0.13 },
  { label: 'Tokyo', latitude: 35.68, longitude: 139.69 },
];
const metric = byId('metric');
const market = byId('market');
const range = byId('range');
const summary = byId('chart-summary');
const transcript = byId('transcript');
const form = byId('composer');
const editor = byId('editor');
const launcher = byId('launcher');
const field = createStarfield(byId('sky'));
const popover = createChatPopover(byId('chat'), { launcher });
const mime = 'application/x-demo-metric';
const chip = label => ({ label, kind: 'metric' });
const composer = createChipComposer(editor, {
  readDrop: transfer => transfer.types.includes(mime) ? [chip(transfer.getData(mime))] : undefined,
});

function renderChart() {
  const values = [42, 65, 55, 85, 68, 97].map((value, index) => (
    Math.max(20, value - (market.selectedIndex * (index + 3) + metric.selectedIndex * 4 + range.selectedIndex * index))
  ));
  const total = values.reduce((sum, value) => sum + value, 0);
  const displayed = [
    new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(total * 360),
    `${total} deals`,
    new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(total * 12),
  ][metric.selectedIndex];
  summary.textContent = `${displayed} · ${market.value}`;
  byId('bars').setAttribute('aria-label', `${metric.value}, ${market.value}, ${range.value}, ${displayed}`);
  byId('bars').replaceChildren(...values.map((value, index) => {
    const bar = document.createElement('span');
    bar.style.setProperty('--share', `${value}%`);
    bar.style.setProperty('--bar', index);
    bar.setAttribute('aria-hidden', 'true');
    return bar;
  }));
}

for (const select of [metric, market, range]) {
  createSearchableSelect(select);
  select.addEventListener('change', renderChart);
}
renderChart();
createGlobe(byId('globe'), {
  yaw: -24, spin: 2.5, markers: markets,
  onSelect(marker) {
    market.value = market.value === marker.label ? 'All markets' : marker.label;
    market.dispatchEvent(new Event('change', { bubbles: true }));
  },
});
byId('atmosphere').addEventListener('click', event => {
  field.element.hidden = !field.element.hidden;
  event.currentTarget.setAttribute('aria-pressed', String(!field.element.hidden));
});
byId('attach-metric').addEventListener('click', event => {
  popover.open(event.currentTarget);
  composer.insert([chip(metric.value)]);
});
byId('attach-metric').addEventListener('dragstart', event => {
  event.dataTransfer.setData(mime, metric.value);
});
editor.addEventListener('keydown', event => {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing || event.target !== editor) return;
  event.preventDefault();
  form.requestSubmit();
});
form.addEventListener('submit', event => {
  event.preventDefault();
  const parts = composer.parts();
  if (!parts.some(part => typeof part !== 'string' || part.trim())) return;
  const message = document.createElement('p');
  message.className = 'sent';
  for (const part of parts) {
    if (typeof part === 'string') message.append(part);
    else {
      const content = document.createElement('strong');
      content.textContent = part.label;
      message.append(content);
    }
  }
  const reply = document.createElement('p');
  reply.textContent = `${metric.value} · ${summary.textContent} · ${range.value}`;
  transcript.append(message, reply);
  transcript.scrollTop = transcript.scrollHeight;
  composer.setParts([]);
  editor.focus();
});
