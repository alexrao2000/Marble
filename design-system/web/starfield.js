export function createStarfield(host, { count = 110, seed = 481, twinkle = true } = {}) {
  const layer = document.createElement('div');
  layer.className = 'ds-starfield';
  layer.setAttribute('aria-hidden', 'true');
  const next = () => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const stars = document.createDocumentFragment();
  for (let i = 0; i < count; i += 1) {
    const star = document.createElement('span');
    star.className = i % 19 === 0 ? 'ds-star ds-star-flare' : 'ds-star';
    star.style.left = `${next() * 100}%`;
    star.style.top = `${next() * 100}%`;
    star.style.setProperty('--star-size', `${1 + next() * 1.8}px`);
    star.style.setProperty('--star-alpha', 0.18 + next() * 0.72);
    if (twinkle && i % 8 === 0) star.style.setProperty('--star-delay', `${-next() * 9}s`);
    stars.append(star);
  }
  layer.append(stars);
  host.prepend(layer);
  return { element: layer, destroy: () => layer.remove() };
}
