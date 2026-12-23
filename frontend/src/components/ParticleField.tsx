import { useEffect, useRef } from 'react';

const palette = ['#edf3ff', '#dbe6ff', '#94bcff', '#b69aff'];

function createDot(col: number, row: number, spacing: number) {
  // Keep each cell stable when the viewport gains or loses rows.
  let seed = Math.imul(col + 2, 73856093) ^ Math.imul(row + 2, 19349663);
  const random = () => {
    seed ^= seed << 13;
    seed ^= seed >>> 17;
    seed ^= seed << 5;
    return (seed >>> 0) / 4294967296;
  };
  random();
  return {
    x: (col + .1 + random() * .8) * spacing,
    y: (row + .1 + random() * .8) * spacing,
    depth: .45 + random() * .55,
    phase: random() * Math.PI * 2,
    color: palette[Math.floor(random() * palette.length)],
    dx: 0, dy: 0,
  };
}

export function ParticleField() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current!;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    const limited = navigator.hardwareConcurrency <= 4 || matchMedia('(pointer: coarse)').matches;
    let dots: ReturnType<typeof createDot>[] = [];
    let width = 0, height = 0, radius = 0;
    let px = 0, py = 0, force = 0, tiltX = 0, tiltY = 0;
    let frame = 0, last = 0, time = 0;

    function draw(dt: number) {
      time += dt;
      const ease = 1 - Math.exp(-dt * 12);
      const follow = 1 - Math.exp(-dt * 3);
      tiltX += ((px / width - .5) * force * 9 - tiltX) * follow;
      tiltY += ((py / height - .5) * force * 9 - tiltY) * follow;
      ctx!.clearRect(0, 0, width, height);
      for (const dot of dots) {
        const { depth, phase } = dot;
        const angle = time * (.18 + depth * .14) + phase;
        const x = dot.x + depth * (Math.sin(angle) * 7 + tiltX);
        const y = dot.y + depth * (Math.cos(angle * .83 + phase) * 6 + tiltY);
        const rx = x - px, ry = y - py;
        const weight = Math.max(0, 1 - (rx * rx + ry * ry) / (radius * radius));
        // A soft radial push with a small tangential component.
        const push = force * weight * weight * depth * .58;
        dot.dx += ((rx - ry * .22) * push - dot.dx) * ease;
        dot.dy += ((ry + rx * .22) * push - dot.dy) * ease;
        ctx!.globalAlpha = .08 + depth * .46 + .055 * Math.sin(angle * 1.6) + weight * force * .22;
        ctx!.fillStyle = dot.color;
        ctx!.beginPath();
        ctx!.arc(x + dot.dx, y + dot.dy, .49 + depth * .55, 0, Math.PI * 2);
        ctx!.fill();
      }
      force *= Math.exp(-dt * 3.8);
    }

    function tick(now: number) {
      frame = requestAnimationFrame(tick);
      if (now - last < (limited ? 32 : 15)) return;
      draw(Math.min(.05, (now - last) / 1000));
      last = now;
    }

    function refresh() {
      cancelAnimationFrame(frame);
      force = tiltX = tiltY = 0;
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      if (document.hidden || !width || !height) return;
      const scale = Math.min(devicePixelRatio, limited ? 1.5 : 2, Math.sqrt(4000000 / (width * height)));
      canvas.width = Math.round(width * scale);
      canvas.height = Math.round(height * scale);
      ctx!.setTransform(canvas.width / width, 0, 0, canvas.height / height, 0, 0);
      const spacing = Math.max(limited ? 43 : 37, Math.sqrt(width * height / (limited ? 650 : 1700)));
      radius = Math.min(180, Math.max(115, width * .15));
      dots = [];
      for (let row = -1; row <= Math.ceil(height / spacing); row++) {
        for (let col = -1; col <= Math.ceil(width / spacing); col++) {
          dots.push(createDot(col, row, spacing));
        }
      }
      draw(0);
      last = performance.now();
      if (!reduced.matches) frame = requestAnimationFrame(tick);
    }

    function point(event: PointerEvent) {
      if (!event.isPrimary || reduced.matches) return;
      px = event.clientX;
      py = event.clientY;
      force = 1;
    }

    const controller = new AbortController();
    const options = { passive: true, signal: controller.signal };
    window.addEventListener('pointermove', point, options);
    window.addEventListener('pointerdown', point, options);
    window.addEventListener('resize', refresh, options);
    document.addEventListener('visibilitychange', refresh, options);
    reduced.addEventListener('change', refresh, options);
    refresh();
    return () => {
      controller.abort();
      cancelAnimationFrame(frame);
    };
  }, []);

  return <canvas ref={ref} className="particle-field" aria-hidden="true" />;
}
