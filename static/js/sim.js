// The delay simulation: the pan-tilt camera's loop, with the numbers measured on 11 December 2026.
//
// It runs the same follower as pantilt/track.py. Thirty times a second the tracker gets a picture
// that is `delay` old and moves its aim:
//   plain        aim += gain × offset                                (track.py, predict=False)
//   predicting   aim += gain × (aim sent 0.26 s ago + offset / 0.85 − aim)  (a Smith predictor)
// The camera turns 0.85° for each degree asked, offsets under 1° are ignored, and no step is bigger
// than 8°, as on the real one. The tracker answers a frame one frame later, so a move shows up
// eight frames after it is sent: the same loop as the simulation behind the pan-tilt page's table
// (30% swings out of control, 10% overshoots 14%, 8% overshoots 4%).
(() => {
  const fig = document.querySelector("[data-sim]");
  if (!fig) return;
  const canvas = fig.querySelector("canvas");
  const ctx = canvas.getContext("2d");
  const gainIn = fig.querySelector('[name="gain"]');
  const delayIn = fig.querySelector('[name="delay"]');
  const smithIn = fig.querySelector('[name="smith"]');
  const gainOut = gainIn.nextElementSibling;
  const delayOut = delayIn.nextElementSibling;
  const presets = [...fig.querySelectorAll("[data-preset]")];
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const FPS = 30, DT = 1 / FPS, SCALE = 0.85, DEADBAND = 1, MAX_STEP = 8, ESTIMATE = 0.26;
  const PRESETS = { plan: { gain: 30, smith: false }, slow: { gain: 8, smith: false }, smith: { gain: 30, smith: true } };
  const INK = "#141414", RED = "#c8341f", MUTED = "#5c5c5c";
  const FONT = '500 13.5px "Source Sans 3", system-ui, sans-serif';
  // Where the target jumps when nobody is steering, in degrees from the middle (x right, y down)
  const JUMPS = [[-26, -6], [20, 8], [-8, 12], [32, -9], [-34, 5], [12, -12], [0, 0]];

  let w = 0, h = 0, k = 5, limX = 70, limY = 25;   // k: pixels per degree
  let t = 0, acc = 0, last = 0, running = false, visible = false;
  let aim = { x: 0, y: 0 };                         // where the servos are aimed, servo degrees
  let sent = [{ t: -Infinity, x: 0, y: 0 }];        // every aim sent, oldest first
  const trail = [];
  const target = { x: 0, y: 0 };
  let steering = false, lastInput = -1e9, jump = 0, nextJump = 0.8;

  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const aimAt = (when) => {
    let a = sent[0];
    for (const e of sent) { if (e.t > when) break; a = e; }
    return a;
  };
  const plainStep = (offset, gain) => (Math.abs(offset) < DEADBAND ? 0 : clamp(gain * offset, -MAX_STEP, MAX_STEP));
  const predictStep = (error, gain) => (Math.abs(error) * SCALE < DEADBAND ? 0 : clamp(gain * error, -MAX_STEP, MAX_STEP));

  function tick() {
    t += DT;
    const gain = gainIn.value / 100, delay = delayIn.value / 1000;
    if (!steering && !reduce && t >= nextJump) {
      const [x, y] = JUMPS[jump++ % JUMPS.length];
      target.x = clamp(x, -limX + 6, limX - 6);
      target.y = clamp(y, -limY + 4, limY - 4);
      nextJump = t + 2.4;
    }
    const seen = aimAt(t - delay - DT);              // the picture shows an old aim
    const ox = target.x - SCALE * seen.x, oy = target.y - SCALE * seen.y;
    let x = aim.x, y = aim.y;
    if (smithIn.checked) {
      const old = aimAt(t - ESTIMATE);
      x += predictStep(old.x + ox / SCALE - aim.x, gain);
      y += predictStep(old.y + oy / SCALE - aim.y, gain);
    } else {
      x += plainStep(ox, gain);
      y += plainStep(oy, gain);
    }
    aim = { x: clamp(x, -limX / SCALE, limX / SCALE), y: clamp(y, -limY / SCALE, limY / SCALE) };
    sent.push({ t, x: aim.x, y: aim.y });
    while (sent.length > 2 && sent[1].t < t - 2) sent.shift();
    trail.push([SCALE * aim.x, SCALE * aim.y]);
    if (trail.length > 54) trail.shift();
  }

  function frameAt(cx, cy, dashed) {
    const fw = Math.max(22 * k, 66), fh = fw * 15 / 22, x0 = cx - fw / 2, y0 = cy - fh / 2;
    ctx.lineWidth = dashed ? 1 : 2;
    ctx.strokeStyle = dashed ? MUTED : RED;
    if (dashed) {
      ctx.setLineDash([5, 4]);
      ctx.strokeRect(x0, y0, fw, fh);
      ctx.setLineDash([]);
    } else {
      const c = Math.min(16, fw / 4);
      ctx.beginPath();
      for (const [px, py, sx, sy] of [[x0, y0, 1, 1], [x0 + fw, y0, -1, 1], [x0, y0 + fh, 1, -1], [x0 + fw, y0 + fh, -1, -1]]) {
        ctx.moveTo(px + sx * c, py); ctx.lineTo(px, py); ctx.lineTo(px, py + sy * c);
      }
      ctx.stroke();
    }
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(cx - 6, cy); ctx.lineTo(cx + 6, cy); ctx.moveTo(cx, cy - 6); ctx.lineTo(cx, cy + 6);
    ctx.stroke();
  }

  function draw() {
    ctx.clearRect(0, 0, w, h);
    const cx = w / 2, cy = h / 2;
    // squared paper: a line every 5°, darker every 30°
    for (let d = 0; d * k <= w / 2; d += 5) {
      ctx.strokeStyle = d % 30 === 0 ? "rgba(0,0,0,0.12)" : "rgba(0,0,0,0.05)";
      for (const s of d ? [-1, 1] : [1]) {
        const x = Math.round(cx + s * d * k) + 0.5;
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
      }
    }
    for (let d = 0; d * k <= h / 2; d += 5) {
      ctx.strokeStyle = d % 30 === 0 ? "rgba(0,0,0,0.12)" : "rgba(0,0,0,0.05)";
      for (const s of d ? [-1, 1] : [1]) {
        const y = Math.round(cy + s * d * k) + 0.5;
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
      }
    }
    const seen = aimAt(t - delayIn.value / 1000 - DT);
    frameAt(cx + SCALE * seen.x * k, cy + SCALE * seen.y * k, true);
    if (trail.length > 1) {
      ctx.strokeStyle = "rgba(200, 52, 31, 0.3)";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      trail.forEach(([x, y], i) => (i ? ctx.lineTo(cx + x * k, cy + y * k) : ctx.moveTo(cx + x * k, cy + y * k)));
      ctx.stroke();
    }
    frameAt(cx + SCALE * aim.x * k, cy + SCALE * aim.y * k, false);
    const tx = cx + target.x * k, ty = cy + target.y * k;
    ctx.fillStyle = INK;
    ctx.beginPath(); ctx.arc(tx, ty, 5, 0, 2 * Math.PI); ctx.fill();
    ctx.strokeStyle = INK;
    ctx.beginPath(); ctx.arc(tx, ty, 10, 0, 2 * Math.PI); ctx.stroke();

    ctx.font = FONT;
    ctx.textBaseline = "top";
    ctx.fillStyle = MUTED;
    const mode = smithIn.checked ? "Remembering moves sent" : "Plain follower";
    const off = Math.hypot(target.x - SCALE * aim.x, target.y - SCALE * aim.y);
    const narrow = w < 620;
    ctx.fillText(`${mode} · ${gainIn.value}% per frame · ${delayIn.value} ms delay`, 12, 11);
    if (narrow) {
      ctx.fillText(`Camera off target by ${off.toFixed(1)}°`, 12, 30);
    } else {
      ctx.textAlign = "right";
      ctx.fillText(`camera off target by ${off.toFixed(1)}°`, w - 12, 11);
      ctx.textAlign = "left";
    }
    ctx.textBaseline = "bottom";
    const hint = steering ? (narrow ? "You're steering." : "You're steering. Move away to let it jump by itself.")
      : narrow ? "Tap or drag on the grid to steer the target."
      : reduce ? "Move your pointer over the grid to steer the target." : "The target jumps by itself. Move your pointer here to steer it.";
    ctx.fillText(hint, 12, h - 10);
  }

  function loop(now) {
    if (!running) return;
    acc += Math.min(0.25, last ? (now - last) / 1000 : 0);
    last = now;
    while (acc >= DT) { tick(); acc -= DT; }
    if (steering && performance.now() - lastInput > 3500) { steering = false; nextJump = t + 0.6; }
    draw();
    requestAnimationFrame(loop);
  }
  function start() {
    if (running || !visible || document.hidden) return;
    running = true; last = 0;
    requestAnimationFrame(loop);
  }
  function stop() { running = false; }

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    k = Math.max(2, w / 190);                       // about 190° across, like the servo's sweep and more
    limX = Math.min(70, w / 2 / k - 10);
    limY = Math.max(8, h / 2 / k - 6);
    draw();
  }

  function steerTo(clientX, clientY) {
    const r = canvas.getBoundingClientRect();
    target.x = clamp((clientX - r.left - w / 2) / k, -limX, limX);
    target.y = clamp((clientY - r.top - h / 2) / k, -limY, limY);
    steering = true; lastInput = performance.now();
    start();
  }
  canvas.addEventListener("pointermove", (e) => {
    if (e.pointerType === "touch" && !e.buttons) return;
    steerTo(e.clientX, e.clientY);
  });
  canvas.addEventListener("pointerdown", (e) => steerTo(e.clientX, e.clientY));
  canvas.addEventListener("keydown", (e) => {
    const d = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, -5], ArrowDown: [0, 5] }[e.key];
    if (!d) return;
    e.preventDefault();
    target.x = clamp(target.x + d[0], -limX, limX);
    target.y = clamp(target.y + d[1], -limY, limY);
    steering = true; lastInput = performance.now();
    start();
  });

  function show() {
    gainOut.textContent = `${gainIn.value}%`;
    delayOut.textContent = `${delayIn.value} ms`;
    presets.forEach((b) => {
      const p = PRESETS[b.dataset.preset];
      b.setAttribute("aria-pressed", String(p.gain === Number(gainIn.value) && p.smith === smithIn.checked));
    });
    if (!running) draw();
  }
  presets.forEach((b) => b.addEventListener("click", () => {
    const p = PRESETS[b.dataset.preset];
    gainIn.value = p.gain;
    smithIn.checked = p.smith;
    nextJump = Math.min(nextJump, t + 0.5);       // show the next jump soon
    show();
  }));
  [gainIn, delayIn, smithIn].forEach((el) => el.addEventListener("input", show));

  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; visible ? start() : stop(); }).observe(canvas);
  document.addEventListener("visibilitychange", () => (document.hidden ? stop() : start()));
  document.fonts && document.fonts.ready.then(() => !running && draw());
  show();
  resize();
})();
