const radians = Math.PI / 180;
const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const wrap = degrees => ((degrees + 180) % 360 + 360) % 360 - 180;

function projection(yaw, pitch) {
  const sinPitch = Math.sin(pitch * radians);
  const cosPitch = Math.cos(pitch * radians);
  return (latitude, longitude) => {
    const lat = latitude * radians;
    const lon = (longitude - yaw) * radians;
    const altitude = Math.sin(lat);
    const meridian = Math.cos(lat) * Math.cos(lon);
    return {
      x: Math.cos(lat) * Math.sin(lon),
      y: meridian * sinPitch - altitude * cosPitch,
      depth: altitude * sinPitch + meridian * cosPitch,
    };
  };
}

export function projectGlobePoint(latitude, longitude, yaw = 0, pitch = 0) {
  return projection(yaw, pitch)(latitude, longitude);
}

export function createGlobe(host, {
  yaw = 0, pitch = 15, spin = 3, markers = [], texture, onSelect, label = 'Interactive globe',
} = {}) {
  const controller = new AbortController();
  const { signal } = controller;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const root = document.createElement('div');
  root.className = 'ds-globe';
  root.setAttribute('role', 'group');
  root.setAttribute('aria-label', label);
  const canvas = document.createElement('canvas');
  canvas.tabIndex = 0;
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', 'Drag or use the arrow keys to rotate');
  const points = document.createElement('div');
  points.className = 'ds-globe-markers';
  root.append(canvas, points);
  host.append(root);
  const ctx = canvas.getContext('2d');
  let frame, previous, lastDraw, resumeAt = 0, drag, texturePixels, surface;
  let yawVelocity = 0, pitchVelocity = 0;
  let inView = true;
  yaw = wrap(yaw);
  pitch = clamp(pitch, -89, 89);
  let buttons = [];

  function renderTexture(radius, size) {
    const source = texturePixels;
    const { pixels, normals } = surface;
    const sinPitch = Math.sin(pitch * radians);
    const cosPitch = Math.cos(pitch * radians);
    const offset = yaw / 360;
    for (let i = 0; i < normals.length; i += 3) {
      const x = normals[i];
      const y = normals[i + 1];
      const z = normals[i + 2];
      if (z < 0) continue;
      const latitude = Math.asin(clamp(z * sinPitch - y * cosPitch, -1, 1));
      const longitude = Math.atan2(x, y * sinPitch + z * cosPitch);
      const u = (longitude / (2 * Math.PI) + offset + 1.5) % 1;
      const v = 0.5 - latitude / Math.PI;
      const from = 4 * (Math.min(source.height - 1, Math.floor(v * source.height)) * source.width + Math.floor(u * source.width));
      const to = i / 3 * 4;
      const shade = clamp(0.65 + (z - x * 0.5 - y * 0.35) * 0.38, 0.45, 1.15);
      for (let channel = 0; channel < 3; channel++) pixels.data[to + channel] = source.data[from + channel] * shade;
      pixels.data[to + 3] = source.data[from + 3];
    }
    surface.context.putImageData(pixels, 0, 0);
    ctx.drawImage(surface.canvas, size / 2 - radius, size / 2 - radius, radius * 2, radius * 2);
  }

  function makeSurface(radius) {
    const sampler = document.createElement('canvas');
    sampler.width = sampler.height = Math.max(1, Math.round(radius * 2));
    const context = sampler.getContext('2d');
    const pixels = context.createImageData(sampler.width, sampler.height);
    const normals = new Float32Array(sampler.width * sampler.height * 3);
    for (let row = 0; row < sampler.height; row++) {
      for (let col = 0; col < sampler.width; col++) {
        const i = (row * sampler.width + col) * 3;
        const x = 2 * (col + 0.5) / sampler.width - 1;
        const y = 2 * (row + 0.5) / sampler.height - 1;
        const depthSquared = 1 - x * x - y * y;
        normals[i] = x;
        normals[i + 1] = y;
        normals[i + 2] = depthSquared < 0 ? -1 : Math.sqrt(depthSquared);
      }
    }
    return { canvas: sampler, context, normals, pixels };
  }

  function draw() {
    const size = canvas.width;
    if (!ctx || !size || !root.clientWidth) return;
    const radius = size * 0.465;
    const center = size / 2;
    const project = projection(yaw, pitch);
    const styles = getComputedStyle(root);
    ctx.clearRect(0, 0, size, size);
    const ocean = ctx.createRadialGradient(size * 0.36, size * 0.27, size * 0.02, center, center, radius);
    ocean.addColorStop(0, styles.getPropertyValue('--ds-globe-light').trim() || '#2f6386');
    ocean.addColorStop(1, styles.getPropertyValue('--ds-globe-dark').trim() || '#0b1b35');
    ctx.beginPath();
    ctx.arc(center, center, radius, 0, 2 * Math.PI);
    ctx.fillStyle = ocean;
    ctx.fill();

    if (texturePixels) {
      surface ??= makeSurface(radius);
      renderTexture(radius, size);
    } else {
      ctx.beginPath();
      function curve(latAt, lonAt, start, end) {
        let front = false;
        for (let i = start; i <= end; i += 2) {
          const p = project(latAt(i), lonAt(i));
          if (p.depth >= 0) {
            const x = center + p.x * radius;
            const y = center + p.y * radius;
            if (front) ctx.lineTo(x, y);
            else ctx.moveTo(x, y);
          }
          front = p.depth >= 0;
        }
      }
      for (let lat = -60; lat <= 60; lat += 20) curve(() => lat, lon => lon, -180, 180);
      for (let lon = -180; lon < 180; lon += 20) curve(lat => lat, () => lon, -90, 90);
      ctx.strokeStyle = styles.getPropertyValue('--ds-globe-grid').trim() || '#a7deff70';
      ctx.lineWidth = size / 360;
      ctx.stroke();
    }
    ctx.beginPath();
    ctx.arc(center, center, radius, 0, 2 * Math.PI);
    ctx.strokeStyle = '#b5ddff91';
    ctx.lineWidth = size / 250;
    ctx.stroke();

    for (const { marker, button } of buttons) {
      const p = project(marker.latitude, marker.longitude);
      button.hidden = p.depth <= 0.08;
      if (!button.hidden) {
        button.style.left = `${50 + p.x * 46.5}%`;
        button.style.top = `${50 + p.y * 46.5}%`;
        button.style.zIndex = String(Math.round(p.depth * 100));
      }
    }
  }

  function pauseSpin() {
    resumeAt = performance.now() + 2500;
  }

  function tick(now) {
    frame = undefined;
    const elapsed = Math.min(34, now - (previous ?? now));
    previous = now;
    if (!drag && !motion.matches) {
      if (Math.hypot(yawVelocity, pitchVelocity) > 0.008) {
        yaw = wrap(yaw + yawVelocity * elapsed);
        pitch = clamp(pitch + pitchVelocity * elapsed, -89, 89);
        const decay = Math.exp(-elapsed / 150);
        yawVelocity *= decay;
        pitchVelocity *= decay;
        pauseSpin();
        draw();
      } else if (spin && !points.contains(document.activeElement) && now >= resumeAt && now - (lastDraw ?? 0) >= 30) {
        yaw = wrap(yaw + spin * (lastDraw ? Math.min(60, now - lastDraw) : elapsed) / 1000);
        lastDraw = now;
        draw();
      }
    }
    schedule();
  }

  function schedule() {
    if (frame === undefined && !document.hidden && inView && !motion.matches && !drag &&
        (spin || Math.hypot(yawVelocity, pitchVelocity) > 0.008)) frame = requestAnimationFrame(tick);
  }

  function setOrientation(longitude, latitude) {
    yaw = wrap(longitude);
    pitch = clamp(latitude, -89, 89);
    yawVelocity = pitchVelocity = 0;
    pauseSpin();
    draw();
    schedule();
  }

  function setMarkers(value) {
    points.replaceChildren();
    buttons = value.map(marker => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'ds-globe-marker ds-focus';
      button.textContent = marker.shortLabel ?? marker.label;
      button.setAttribute('aria-label', marker.label);
      button.addEventListener('click', () => onSelect?.(marker));
      points.append(button);
      return { marker, button };
    });
    draw();
  }

  canvas.addEventListener('pointerdown', event => {
    if (event.button !== 0 || drag) return;
    canvas.setPointerCapture(event.pointerId);
    yawVelocity = pitchVelocity = 0;
    drag = { id: event.pointerId, x: event.clientX, y: event.clientY, time: event.timeStamp };
    root.dataset.dragging = '';
  }, { signal });
  canvas.addEventListener('pointermove', event => {
    if (drag?.id !== event.pointerId) return;
    const scale = 150 / canvas.clientWidth;
    const dx = (drag.x - event.clientX) * scale;
    const dy = (event.clientY - drag.y) * scale;
    const elapsed = Math.max(8, event.timeStamp - drag.time);
    yaw = wrap(yaw + dx);
    pitch = clamp(pitch + dy, -89, 89);
    yawVelocity = clamp(dx / elapsed, -0.65, 0.65);
    pitchVelocity = clamp(dy / elapsed, -0.5, 0.5);
    drag.x = event.clientX;
    drag.y = event.clientY;
    drag.time = event.timeStamp;
    draw();
  }, { signal });
  canvas.addEventListener('lostpointercapture', event => {
    if (drag?.id !== event.pointerId) return;
    if (event.timeStamp - drag.time > 110 || motion.matches) yawVelocity = pitchVelocity = 0;
    drag = undefined;
    delete root.dataset.dragging;
    pauseSpin();
    schedule();
  }, { signal });
  canvas.addEventListener('keydown', event => {
    const delta = { ArrowLeft: [-12, 0], ArrowRight: [12, 0], ArrowUp: [0, 10], ArrowDown: [0, -10] }[event.key];
    if (!delta) return;
    event.preventDefault();
    setOrientation(yaw + delta[0], pitch + delta[1]);
  }, { signal });

  const observer = new ResizeObserver(() => {
    const size = Math.max(1, Math.min(480, Math.round(root.clientWidth * devicePixelRatio)));
    if (size !== canvas.width) {
      canvas.width = canvas.height = size;
      surface = undefined;
    }
    draw();
  });
  observer.observe(root);
  const visibility = new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
    schedule();
  });
  visibility.observe(root);
  document.addEventListener('visibilitychange', schedule, { signal });
  motion.addEventListener('change', schedule, { signal });
  setMarkers(markers);
  if (texture) {
    const image = typeof texture === 'string' ? new Image() : texture;
    const load = () => {
      try {
        const source = document.createElement('canvas');
        source.width = image.naturalWidth || image.width;
        source.height = image.naturalHeight || image.height;
        const context = source.getContext('2d');
        context.drawImage(image, 0, 0);
        texturePixels = context.getImageData(0, 0, source.width, source.height);
        draw();
      } catch {
        // A missing or unreadable texture leaves the built-in grid visible.
      }
    };
    if (typeof texture === 'string') {
      image.addEventListener('load', load, { signal, once: true });
      image.crossOrigin = 'anonymous';
      image.src = texture;
    } else if (image.complete === false) {
      image.addEventListener('load', load, { signal, once: true });
    } else {
      load();
    }
  }
  schedule();

  return {
    setOrientation, setMarkers,
    getOrientation: () => ({ yaw, pitch }),
    destroy() {
      controller.abort();
      observer.disconnect();
      visibility.disconnect();
      cancelAnimationFrame(frame);
      root.remove();
    },
  };
}
