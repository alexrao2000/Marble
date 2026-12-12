export function createChipComposer(editor, { onChange, readDrop } = {}) {
  const controller = new AbortController();
  const { signal } = controller;
  const chips = new WeakMap();
  const before = editor.getAttribute('contenteditable');
  editor.contentEditable = 'true';
  let lastRange;
  const breaks = new Set(['DIV', 'P', 'LI']);

  function parts() {
    if (editor.childNodes.length === 1 && editor.firstChild.nodeName === 'BR') return [];
    const result = [];
    function append(text) {
      if (!text) return;
      if (typeof result.at(-1) === 'string') result[result.length - 1] += text;
      else result.push(text);
    }
    function visit(node) {
      if (node.nodeType === Node.TEXT_NODE) return append(node.data);
      if (chips.has(node)) return result.push(chips.get(node));
      if (node.nodeName === 'BR') return append('\n');
      const isBlock = node !== editor && breaks.has(node.nodeName);
      if (isBlock && node.previousSibling && !result.at(-1)?.endsWith?.('\n')) append('\n');
      if (isBlock && node.childNodes.length === 1 && node.firstChild.nodeName === 'BR') return;
      node.childNodes.forEach(visit);
      if (isBlock && node.nextSibling && !result.at(-1)?.endsWith?.('\n')) append('\n');
    }
    visit(editor);
    return result;
  }

  function changed() {
    const value = parts();
    editor.toggleAttribute('data-empty', !value.length);
    onChange?.(value);
  }

  function partNode(part) {
    if (typeof part === 'string') return document.createTextNode(part);
    if (typeof part?.label !== 'string' || !part.label.trim()) throw new TypeError('A chip needs a label');
    const chip = document.createElement('span');
    chip.className = 'ds-composer-chip';
    chip.contentEditable = 'false';
    const label = document.createElement('span');
    label.textContent = part.label;
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.dataset.chipRemove = '';
    remove.setAttribute('aria-label', `Remove ${part.label}`);
    remove.textContent = '×';
    chip.append(label, remove);
    chips.set(chip, part);
    return chip;
  }

  function inside(range) {
    return range && editor.contains(range.startContainer) && editor.contains(range.endContainer);
  }

  function select(range) {
    editor.focus({ preventScroll: true });
    const selection = document.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    lastRange = range.cloneRange();
  }

  function insert(value, point) {
    const fragment = document.createDocumentFragment();
    value.forEach(part => fragment.append(partNode(part)));
    const tail = fragment.lastChild;
    if (!tail) return;
    const selection = document.getSelection();
    const current = selection.rangeCount ? selection.getRangeAt(0) : null;
    const position = point && document.caretPositionFromPoint?.(point.x, point.y);
    const range = document.createRange();
    if (position && editor.contains(position.offsetNode) && !position.offsetNode.parentElement?.closest('.ds-composer-chip')) {
      range.setStart(position.offsetNode, position.offset);
    } else if (inside(current) || inside(lastRange)) {
      const previous = inside(current) ? current : lastRange;
      range.setStart(previous.startContainer, previous.startOffset);
      range.setEnd(previous.endContainer, previous.endOffset);
    } else {
      range.selectNodeContents(editor);
      range.collapse(false);
    }
    const chip = range.startContainer.parentElement?.closest('.ds-composer-chip');
    if (chip) { range.setStartAfter(chip); range.collapse(true); }
    if (editor.childNodes.length === 1 && editor.firstChild.nodeName === 'BR') {
      editor.firstChild.remove();
      range.selectNodeContents(editor);
    }
    range.deleteContents();
    range.insertNode(fragment);
    range.setStartAfter(tail);
    range.collapse(true);
    select(range);
    changed();
  }

  document.addEventListener('selectionchange', () => {
    const selection = document.getSelection();
    if (selection.rangeCount && inside(selection.getRangeAt(0))) lastRange = selection.getRangeAt(0).cloneRange();
  }, { signal });
  editor.addEventListener('input', changed, { signal });
  editor.addEventListener('click', event => {
    const chip = event.target.closest('[data-chip-remove]')?.parentElement;
    if (!chips.has(chip)) return;
    const range = document.createRange();
    range.setStartBefore(chip);
    range.collapse(true);
    chip.remove();
    select(range);
    changed();
  }, { signal });
  editor.addEventListener('paste', event => {
    event.preventDefault();
    insert([event.clipboardData.getData('text/plain')]);
  }, { signal });
  editor.addEventListener('dragover', event => event.preventDefault(), { signal });
  editor.addEventListener('drop', event => {
    event.preventDefault();
    const value = readDrop?.(event.dataTransfer) ?? [event.dataTransfer.getData('text/plain')];
    insert(value, { x: event.clientX, y: event.clientY });
  }, { signal });
  changed();
  return {
    parts, insert,
    setParts(value) {
      editor.replaceChildren(...value.map(partNode));
      lastRange = undefined;
      changed();
    },
    destroy() {
      controller.abort();
      // Preserve a usable plain text draft if the enhancement is removed.
      editor.textContent = parts().map(part => typeof part === 'string' ? part : part.label).join('');
      editor.removeAttribute('data-empty');
      if (before === null) editor.removeAttribute('contenteditable');
      else editor.setAttribute('contenteditable', before);
    },
  };
}
