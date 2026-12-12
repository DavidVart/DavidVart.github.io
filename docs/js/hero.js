// The home page's drawing: the pan-tilt mount's five printed parts, straight from the CAD
// (cad/parts/export_wire.py exports every edge), turning slowly on squared paper. It plots itself
// in when the page opens, leans towards the pointer, and turns further as you scroll on.
// Visitors who ask for reduced motion get one still drawing.
(() => {
  const canvas = document.querySelector("[data-wire]");
  const source = document.getElementById("wire-data");
  if (!canvas || !source) return;
  const hero = canvas.closest(".hero");
  const ctx = canvas.getContext("2d");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const INK = [20, 20, 20], RED = "#c8341f", MUTED = "#5c5c5c";
  const FONT = '500 13.5px "Source Sans 3", system-ui, sans-serif';

  const data = JSON.parse(source.textContent);
  const u = data.unit_mm;
  const parts = data.parts.map((p) => ({
    name: p.name,
    anchor: p.anchor.map((v) => v * u),
    paths: p.paths.map((a) => Float32Array.from(a, (v) => v * u)),
  }));
  const total = parts.reduce((n, p) => n + p.paths.length, 0);
  const radius = Math.hypot(...data.size_mm) / 2;

  let w = 0, h = 0, cx = 0, cy = 0, scale = 1, wide = true;
  let start = 0, running = false, visible = true, scrolled = 0;
  const lean = { x: 0, y: 0, tx: 0, ty: 0 };

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    wide = w >= 900;
    if (wide) { cx = w * 0.69; cy = h * 0.5; scale = Math.min(w * 0.5, h * 0.92) / (2 * radius); }
    else { cx = w * 0.5; cy = h * 0.255; scale = Math.min(w * 0.84, h * 0.36) / (2 * radius); }
    if (!running) draw(performance.now());
  }

  function draw(now) {
    ctx.clearRect(0, 0, w, h);
    const t = reduce ? 0 : (now - start) / 1000;
    const plot = reduce ? 1 : Math.min(1, t / 2.2);
    const shown = (1 - Math.pow(1 - plot, 3)) * total;
    lean.x += (lean.tx - lean.x) * 0.06;
    lean.y += (lean.ty - lean.y) * 0.06;
    const yaw = 0.62 + t * 0.12 + lean.x * 0.35 + scrolled * 1.6;
    const pitch = 0.4 + lean.y * 0.14 + scrolled * 0.2;
    const cyw = Math.cos(yaw), syw = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    const lift = scrolled * h * 0.18;
    const project = (x, y, z) => {
      const xr = x * cyw - y * syw, yr = x * syw + y * cyw;
      return [cx + xr * scale, cy - lift - (z * cp - yr * sp) * scale, yr * cp + z * sp];
    };

    ctx.lineWidth = wide ? 1.15 : 1;
    ctx.lineJoin = "round";
    let drawn = 0;
    outer: for (const part of parts) {
      for (const path of part.paths) {
        if (drawn >= shown) break outer;
        const n = path.length / 3;
        const portion = Math.min(1, shown - drawn);
        const last = Math.max(1, Math.floor((n - 1) * portion));
        const a = project(path[0], path[1], path[2]);
        const b = project(path[3 * last], path[3 * last + 1], path[3 * last + 2]);
        const far = 1 - ((a[2] + b[2]) / 2 + radius) / (2 * radius);   // 0 near, 1 far
        ctx.strokeStyle = `rgba(${INK[0]}, ${INK[1]}, ${INK[2]}, ${(0.85 - far * 0.62).toFixed(3)})`;
        ctx.beginPath();
        ctx.moveTo(a[0], a[1]);
        for (let i = 1; i <= last; i++) {
          const p = project(path[3 * i], path[3 * i + 1], path[3 * i + 2]);
          ctx.lineTo(p[0], p[1]);
        }
        ctx.stroke();
        drawn += 1;
      }
    }

    // Labels on the parts, once the drawing is in, with leaders pointing away from the middle
    const fade = reduce ? 1 : Math.max(0, Math.min(1, (t - 2.0) / 0.8));
    if (fade > 0 && wide) {
      const mid = project(0, 0, 0);
      ctx.font = FONT;
      ctx.textBaseline = "middle";
      const placed = [];
      for (const part of parts) {
        const [ax, ay] = project(...part.anchor);
        let dx = ax - mid[0], dy = ay - mid[1];
        const len = Math.hypot(dx, dy);
        if (len < 1) { dx = 1; dy = 0; } else { dx /= len; dy /= len; }
        // labels sit on a ring just outside the drawing, so they never land on its lines
        const ex = mid[0] + dx * radius * scale * 0.98;
        let ey = mid[1] + dy * radius * scale * 0.78;
        // nudge a label down until it clears the ones already placed on the same side
        for (let k = 0; k < 8 && placed.some((p) => p.side === (dx >= 0) && Math.abs(p.y - ey) < 19); k++) ey += 19;
        placed.push({ side: dx >= 0, y: ey });
        ctx.globalAlpha = fade;
        ctx.strokeStyle = "rgba(20, 20, 20, 0.45)";
        ctx.lineWidth = 0.8;
        ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(ex, ey);
        ctx.lineTo(ex + (dx >= 0 ? 14 : -14), ey); ctx.stroke();
        ctx.fillStyle = RED;
        ctx.beginPath(); ctx.arc(ax, ay, 2.6, 0, 2 * Math.PI); ctx.fill();
        ctx.fillStyle = MUTED;
        ctx.textAlign = dx >= 0 ? "left" : "right";
        ctx.fillText(part.name, ex + (dx >= 0 ? 19 : -19), ey);
        ctx.globalAlpha = 1;
      }
    }
  }

  let drewAt = 0;
  function loop(now) {
    if (!running) return;
    if (now - drewAt > 31) { drewAt = now; draw(now); }  // 30 drawings a second is plenty for a slow turn
    requestAnimationFrame(loop);
  }
  function play() {
    if (reduce || running || !visible || document.hidden) return;
    running = true;
    requestAnimationFrame(loop);
  }
  function pause() { running = false; }

  hero.addEventListener("pointermove", (e) => {
    const r = hero.getBoundingClientRect();
    lean.tx = (e.clientX - r.left) / r.width - 0.5;
    lean.ty = (e.clientY - r.top) / r.height - 0.5;
  });
  hero.addEventListener("pointerleave", () => { lean.tx = 0; lean.ty = 0; });
  window.addEventListener("scroll", () => {
    scrolled = Math.max(0, Math.min(1, window.scrollY / hero.offsetHeight));
    if (reduce) draw(performance.now());
  }, { passive: true });
  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; visible ? play() : pause(); }).observe(hero);
  document.addEventListener("visibilitychange", () => (document.hidden ? pause() : play()));
  if (document.fonts) document.fonts.ready.then(() => { if (!running) draw(performance.now()); });
  start = performance.now();
  resize();
  play();
})();
