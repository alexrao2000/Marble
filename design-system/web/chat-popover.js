import { addResizeHandles, resizeBounds } from './resize-edges.js';

let nextId = 0;

export function createChatPopover(panel, { launcher, minWidth = 300, minHeight = 280, margin = 16 } = {}) {
  const controller = new AbortController();
  const { signal } = controller;
  const header = panel.querySelector('[data-chat-drag]');
  const dismiss = panel.querySelector('[data-chat-close]');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const initialStyle = panel.getAttribute('style');
  const initialHidden = panel.hidden;
  const initialLauncherHidden = launcher.hidden;
  const initialInert = panel.inert;
  let animation, opener, size, position, gesture;
  const attributes = [
    [panel, 'id', panel.id || `ds-chat-${++nextId}`],
    [panel, 'role', 'dialog'],
    [panel, 'tabindex', '-1'],
    [launcher, 'aria-controls', null],
    [launcher, 'aria-expanded', 'false'],
  ];
  const restoreAttributes = attributes.map(([node, key, value]) => {
    const before = node.getAttribute(key);
    node.setAttribute(key, value ?? panel.id);
    return () => before === null ? node.removeAttribute(key) : node.setAttribute(key, before);
  });
  panel.classList.add('ds-chat-popover');
  panel.hidden = true;

  function limits() {
    const right = Math.max(margin, document.documentElement.clientWidth - margin);
    const bottom = Math.max(margin, innerHeight - margin);
    return {
      left: margin, top: margin, right, bottom,
      minWidth: Math.min(minWidth, right - margin), minHeight: Math.min(minHeight, bottom - margin),
    };
  }

  function layout() {
    if (panel.hidden) return;
    const { top, left, right, bottom, minWidth, minHeight } = limits();
    panel.style.minWidth = `${minWidth}px`;
    panel.style.minHeight = `${minHeight}px`;
    panel.style.maxWidth = `${right - left}px`;
    panel.style.maxHeight = `${bottom - top}px`;
    panel.style.width = size ? `${size.width}px` : '';
    panel.style.height = size ? `${size.height}px` : '';
    const width = panel.offsetWidth;
    const height = panel.offsetHeight;
    panel.style.left = `${Math.max(left, Math.min(right - width, position?.left ?? right - width))}px`;
    panel.style.top = `${Math.max(top, Math.min(bottom - height, position?.top ?? bottom - height))}px`;
  }

  function play(frames, duration) {
    animation?.cancel();
    animation = motion.matches ? undefined : panel.animate(frames, { duration, easing: 'ease-out' });
    return animation;
  }

  function open(trigger = launcher) {
    if (!panel.hidden && !panel.inert) return;
    opener = trigger;
    panel.inert = false;
    panel.hidden = false;
    launcher.hidden = true;
    launcher.setAttribute('aria-expanded', 'true');
    layout();
    panel.focus({ preventScroll: true });
    play([{ opacity: 0, translate: '0 8px' }, { opacity: 1, translate: 'none' }], 170);
  }

  function close() {
    if (panel.hidden || panel.inert) return;
    panel.inert = true;
    const finish = () => {
      panel.hidden = true;
      panel.inert = false;
      launcher.hidden = initialLauncherHidden;
      launcher.setAttribute('aria-expanded', 'false');
      if (opener?.isConnected) opener.focus({ preventScroll: true });
    };
    const exit = play([{ opacity: 1 }, { opacity: 0, translate: '0 8px' }], 130);
    if (exit) exit.onfinish = finish;
    else finish();
  }

  const removeHandles = addResizeHandles(panel, {
    className: 'ds-chat-resize',
    label: 'Resize chat',
    signal,
    onStart() {
      if (gesture || panel.inert) return false;
      gesture = { bounds: panel.getBoundingClientRect() };
    },
    onMove(edge, dx, dy) {
      size = position = resizeBounds(gesture.bounds, edge, dx, dy, limits());
      layout();
    },
    onEnd() { gesture = undefined; },
    onReset() { size = undefined; layout(); },
  });

  header?.addEventListener('pointerdown', event => {
    if (event.button !== 0 || gesture || event.target.closest('button, a, input, select, textarea')) return;
    gesture = { bounds: panel.getBoundingClientRect(), id: event.pointerId, x: event.clientX, y: event.clientY };
    header.setPointerCapture(event.pointerId);
  }, { signal });
  header?.addEventListener('pointermove', event => {
    if (gesture?.id !== event.pointerId) return;
    position = {
      left: gesture.bounds.left + event.clientX - gesture.x,
      top: gesture.bounds.top + event.clientY - gesture.y,
    };
    layout();
  }, { signal });
  header?.addEventListener('lostpointercapture', event => {
    if (gesture?.id === event.pointerId) gesture = undefined;
  }, { signal });
  launcher.addEventListener('click', () => open(), { signal });
  dismiss?.addEventListener('click', close, { signal });
  panel.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || event.defaultPrevented || event.isComposing) return;
    event.preventDefault();
    close();
  }, { signal });
  window.addEventListener('resize', layout, { signal });

  return {
    open, close,
    destroy() {
      animation?.cancel();
      controller.abort();
      removeHandles();
      restoreAttributes.forEach(restore => restore());
      if (initialStyle === null) panel.removeAttribute('style');
      else panel.setAttribute('style', initialStyle);
      panel.classList.remove('ds-chat-popover');
      panel.hidden = initialHidden;
      panel.inert = initialInert;
      launcher.hidden = initialLauncherHidden;
    },
  };
}
