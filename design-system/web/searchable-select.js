let nextId = 0;
const normalize = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase();

export function createSearchableSelect(select, { label, placeholder = 'Search options' } = {}) {
  if (select.multiple || select.size > 1) throw new TypeError('A searchable select requires a single-choice select');
  const controller = new AbortController();
  const { signal } = controller;
  const id = `ds-select-${++nextId}`;
  const labels = [...select.labels];
  const name = () => label || select.getAttribute('aria-label') || labels.map(node => node.textContent.trim()).join(' ') || select.name || 'Options';
  const originalTabIndex = select.getAttribute('tabindex');
  const originalHidden = select.getAttribute('aria-hidden');
  const trigger = document.createElement('button');
  trigger.type = 'button';
  trigger.className = 'ds-search-trigger ds-field';
  trigger.setAttribute('aria-haspopup', 'listbox');
  trigger.setAttribute('aria-expanded', 'false');
  trigger.setAttribute('aria-controls', `${id}-list`);
  trigger.innerHTML = '<span class="ds-select-value"></span><svg class="ds-chevron" viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="m4 6 4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const triggerValue = trigger.querySelector('.ds-select-value');

  const menu = document.createElement('div');
  menu.className = 'ds-search-menu';
  menu.hidden = true;
  const search = document.createElement('input');
  search.type = 'search';
  search.className = 'ds-field';
  search.autocomplete = 'off';
  search.placeholder = placeholder;
  search.setAttribute('role', 'combobox');
  search.setAttribute('aria-autocomplete', 'list');
  search.setAttribute('aria-controls', `${id}-list`);
  search.setAttribute('aria-expanded', 'false');
  const list = document.createElement('div');
  list.id = `${id}-list`;
  list.className = 'ds-search-list';
  list.setAttribute('role', 'listbox');
  const status = document.createElement('div');
  status.className = 'ds-search-empty';
  status.setAttribute('role', 'status');
  menu.append(search, list, status);
  document.body.append(menu);
  select.after(trigger);
  select.tabIndex = -1;
  select.setAttribute('aria-hidden', 'true');
  select.classList.add('ds-search-native');

  let active = -1;
  let choices = [];

  function position() {
    if (menu.hidden) return;
    const rect = trigger.getBoundingClientRect();
    const below = innerHeight - rect.bottom - 12;
    const above = rect.top - 12;
    const room = below >= 240 || below >= above ? below : above;
    menu.style.width = `${rect.width}px`;
    list.style.maxHeight = `${Math.max(42, Math.min(240, room - 60))}px`;
    menu.style.left = `${rect.left}px`;
    menu.style.top = `${Math.max(4, room === below ? rect.bottom + 4 : rect.top - menu.offsetHeight - 4)}px`;
  }

  function highlight(index, scroll = false) {
    active = index;
    const row = choices[index]?.row;
    if (row) search.setAttribute('aria-activedescendant', row.id);
    else search.removeAttribute('aria-activedescendant');
    choices.forEach((choice, i) => choice.row.toggleAttribute('data-active', i === index));
    if (scroll) row?.scrollIntoView({ block: 'nearest' });
  }

  function render() {
    const query = normalize(search.value.trim());
    list.replaceChildren();
    choices = [];
    [...select.options].forEach((option, index) => {
      const group = option.closest('optgroup');
      if (option.hidden || group?.hidden || !normalize(`${option.label} ${group?.label ?? ''}`).includes(query)) return;
      const row = document.createElement('div');
      row.id = `${id}-option-${index}`;
      row.textContent = option.label;
      row.setAttribute('role', 'option');
      row.setAttribute('aria-selected', String(option.selected));
      if (option.disabled || group?.disabled) row.setAttribute('aria-disabled', 'true');
      else {
        row.dataset.index = String(choices.length);
        choices.push({ row, index });
      }
      list.append(row);
    });
    status.textContent = list.childElementCount ? '' : 'No matching options';
    const selected = choices.findIndex(choice => choice.index === select.selectedIndex);
    highlight(selected < 0 && choices.length ? 0 : selected);
    position();
  }

  function close(restoreFocus = false) {
    if (menu.hidden) return;
    menu.hidden = true;
    trigger.setAttribute('aria-expanded', 'false');
    search.setAttribute('aria-expanded', 'false');
    search.removeAttribute('aria-activedescendant');
    if (restoreFocus) trigger.focus({ preventScroll: true });
  }

  function open() {
    if (trigger.disabled || !menu.hidden) return;
    menu.hidden = false;
    search.value = '';
    trigger.setAttribute('aria-expanded', 'true');
    search.setAttribute('aria-expanded', 'true');
    render();
    search.focus({ preventScroll: true });
  }

  function sync() {
    triggerValue.textContent = select.selectedOptions[0]?.label ?? '';
    trigger.setAttribute('aria-label', `${name()}${triggerValue.textContent ? `, ${triggerValue.textContent}` : ''}`);
    search.setAttribute('aria-label', `Search ${name()}`);
    trigger.disabled = select.matches(':disabled');
    trigger.setAttribute('aria-invalid', String(select.getAttribute('aria-invalid') === 'true'));
    if (trigger.disabled) close();
    if (!menu.hidden) render();
  }

  function choose(index) {
    const choice = choices[index];
    if (!choice) return;
    close(true);
    if (choice.index === select.selectedIndex) return;
    select.selectedIndex = choice.index;
    select.dispatchEvent(new Event('input', { bubbles: true }));
    select.dispatchEvent(new Event('change', { bubbles: true }));
  }

  trigger.addEventListener('click', () => menu.hidden ? open() : close(true), { signal });
  trigger.addEventListener('keydown', event => {
    if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return;
    event.preventDefault();
    open();
  }, { signal });
  search.addEventListener('input', render, { signal });
  search.addEventListener('keydown', event => {
    if (event.isComposing) return;
    if (event.key === 'Escape' || event.key === 'Tab') {
      if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); }
      close(true);
    } else if (event.key === 'Enter') {
      event.preventDefault();
      choose(active);
    } else if (choices.length && ['ArrowUp', 'ArrowDown'].includes(event.key)) {
      const delta = event.key === 'ArrowDown' ? 1 : -1;
      event.preventDefault();
      highlight((active + delta + choices.length) % choices.length, true);
    }
  }, { signal });
  list.addEventListener('click', event => {
    const row = event.target.closest('[data-index]');
    if (row) choose(Number(row.dataset.index));
  }, { signal });
  document.addEventListener('pointerdown', event => {
    if (!menu.contains(event.target) && !trigger.contains(event.target) && !labels.some(node => node.contains(event.target))) close();
  }, { signal });
  document.addEventListener('focusin', event => {
    if (!menu.contains(event.target) && !trigger.contains(event.target)) close();
  }, { signal });
  for (const node of labels) {
    node.addEventListener('click', event => {
      if (event.target.closest('button, a, input, select, textarea')) return;
      event.preventDefault();
      trigger.focus();
    }, { signal });
  }
  select.addEventListener('invalid', event => {
    event.preventDefault();
    trigger.setAttribute('aria-invalid', 'true');
    trigger.focus();
  }, { signal });
  select.addEventListener('change', sync, { signal });
  select.form?.addEventListener('reset', () => queueMicrotask(sync), { signal });
  window.addEventListener('scroll', position, { capture: true, signal });
  window.addEventListener('resize', position, { signal });
  const watcher = new MutationObserver(sync);
  watcher.observe(select, { childList: true, subtree: true, attributes: true, characterData: true });
  const resizer = new ResizeObserver(position);
  resizer.observe(trigger);
  sync();

  return {
    sync,
    destroy() {
      controller.abort();
      watcher.disconnect();
      resizer.disconnect();
      trigger.remove();
      menu.remove();
      select.classList.remove('ds-search-native');
      for (const [key, value] of [['tabindex', originalTabIndex], ['aria-hidden', originalHidden]]) {
        if (value === null) select.removeAttribute(key);
        else select.setAttribute(key, value);
      }
    },
  };
}
