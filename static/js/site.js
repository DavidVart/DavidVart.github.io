// What every page does with JavaScript. The page reads fine without any of it.
//   - looping videos play while they're on screen and pause when they leave it
//   - photos appear layer by layer as if printed, section rules draw across, the timeline's bars
//     grow, and charts trace their measurements, each once, when it comes into view
//   - on project pages, the contents in the margin follow the section you're reading
// Visitors who ask their system for reduced motion get everything at once and no autoplay.
(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Videos
  const watch = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) {
      if (isIntersecting) target.play().catch(() => {});
      else target.pause();
    }
  }, { threshold: 0.25 });
  document.querySelectorAll("video[data-autoplay]").forEach((v) => {
    v.muted = true;
    if (reduce) v.controls = true;
    else watch.observe(v);
  });

  // Charts: give each measured line its length, so it can be traced
  document.querySelectorAll("figure.chart svg path").forEach((p) => {
    if (p.getAttribute("stroke-dasharray") || p.getAttribute("fill") !== "none") return;
    p.style.setProperty("--len", p.getTotalLength().toFixed(1));
    p.classList.add("draw");
  });

  // Things that happen once, when they come into view
  const targets = document.querySelectorAll(".reveal, .block, figure.chart");
  if (reduce || !("IntersectionObserver" in window)) {
    targets.forEach((t) => t.classList.add("in"));
  } else {
    const once = new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (!e.isIntersecting) continue;
        e.target.classList.add("in");
        once.unobserve(e.target);
      }
    }, { rootMargin: "0px 0px -10% 0px", threshold: 0.15 });
    targets.forEach((t) => once.observe(t));
  }

  // Contents in the margin: mark the section being read
  const links = [...document.querySelectorAll(".toc a")];
  if (links.length) {
    const heads = links.map((a) => document.getElementById(a.getAttribute("href").slice(1)));
    let ticking = false;
    const spy = () => {
      ticking = false;
      let current = 0;
      heads.forEach((h, i) => { if (h && h.getBoundingClientRect().top < window.innerHeight * 0.32) current = i; });
      links.forEach((a, i) => a.classList.toggle("active", i === current));
    };
    window.addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(spy); } }, { passive: true });
    spy();
  }
})();
