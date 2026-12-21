// Shared behaviour for the homepage and the Blog tab (terminal theme).
// Everything here is progressive: the pages are complete without it.
(() => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));

  /* ---- Agent trace on the homepage (decorative; real content is static) ---- */
  const trace = $(".trace"), loopTags = $$(".loop span");
  const setPhase = ph => loopTags.forEach(s => s.classList.toggle("on", s.dataset.ph === ph));
  if (trace) {
    // Fill the counts from the page itself so the trace never goes stale.
    const fill = (k, v) => $$(`[data-fill="${k}"]`, trace).forEach(el => { el.textContent = v; });
    const first = $("#recent .row");
    fill("recent", $$("#recent .row").length);
    fill("pubs", $$(".pubs > li").length);
    fill("jobs", $$("#job .entry").length);
    fill("schools", $$("#education .entry").length);
    if (first) fill("latest", `${$(".row-date", first).textContent} ${$(".row-title", first).textContent}`);

    const lines = $$(".ln", trace);
    if (reduce) setPhase("i");
    else {
      const cmdEl = $(".c", lines[0]), full = cmdEl.textContent;
      trace.classList.add("typing");
      lines.slice(1).forEach(l => l.classList.add("pending"));
      cmdEl.textContent = "";
      let i = 0;
      const typeCmd = () => {
        if (document.hidden) { setTimeout(typeCmd, 200); return; }
        cmdEl.textContent = full.slice(0, ++i);
        if (i < full.length) setTimeout(typeCmd, 22 + Math.random() * 30);
        else setTimeout(() => stream(1), 260);
      };
      const stream = k => {
        if (k >= lines.length) { trace.classList.remove("typing"); return; }
        const ph = lines[k].dataset.ph; if (ph) setPhase(ph === "d" ? "i" : ph);
        lines[k].classList.remove("pending");
        setTimeout(() => stream(k + 1), 150 + Math.random() * 170);
      };
      setTimeout(typeCmd, 350);
      let cyc = 0; const phases = ["o", "a", "i"];
      setTimeout(function cycle() {
        if (!document.hidden && !trace.classList.contains("typing")) setPhase(phases[cyc++ % 3]);
        setTimeout(cycle, 1400);
      }, 4200);
    }
  }

  /* ---- Filters: one type and one tag at a time; each chip shows what clicking it would leave ---- */
  $$("[data-filterable]").forEach(box => {
    const rows = $$(".row", box);
    const typeChips = $$("[data-type]", box).filter(c => c.tagName === "BUTTON");
    const tagChips = $$("[data-filter-tag]", box);
    const badge = $(".count", box.closest(".log") || box);
    const noun = badge ? badge.dataset.noun || "entries" : "";
    let type = "all", tag = "all";
    const match = (r, ty, tg) => (ty === "all" || r.dataset.type === ty) &&
      (tg === "all" || r.dataset.tags.split("|").includes(tg));
    const count = (ty, tg) => rows.filter(r => match(r, ty, tg)).length;
    const apply = () => {
      typeChips.forEach(c => {
        c.setAttribute("aria-pressed", c.dataset.type === type);
        $("span", c).textContent = count(c.dataset.type, tag);
      });
      tagChips.forEach(c => {
        const n = count(type, c.dataset.filterTag);
        c.setAttribute("aria-pressed", c.dataset.filterTag === tag);
        $("span", c).textContent = n;
        c.disabled = n === 0 && c.dataset.filterTag !== tag;
      });
      $$("button.tag", box).forEach(b => b.setAttribute("aria-pressed", b.dataset.tag === tag));
      let shown = 0;
      rows.forEach(r => { r.hidden = !match(r, type, tag); if (!r.hidden) shown++; });
      if (badge) badge.textContent = shown === rows.length ? `${rows.length} ${noun}` : `${shown} / ${rows.length} match`;
      update();
    };
    typeChips.forEach(c => c.addEventListener("click", () => { type = c.dataset.type; apply(); }));
    tagChips.forEach(c => c.addEventListener("click", () => { tag = c.dataset.filterTag; apply(); }));
    $$("button.tag", box).forEach(b => b.addEventListener("click", () => {
      tag = tag === b.dataset.tag ? "all" : b.dataset.tag; apply();
    }));
  });

  /* ---- Status line: scroll-spy + percent ---- */
  const secs = $$(".log"), stSec = $("#st-sec"), stPct = $("#st-pct");
  let ticking = false;
  function update() {
    ticking = false;
    if (!stSec) return;
    const y = window.scrollY, max = document.documentElement.scrollHeight - window.innerHeight;
    stPct.textContent = (max > 0 ? Math.round(Math.min(1, y / max) * 100) : 0) + "%";
    let cur = stSec.dataset.home || "home";
    for (const s of secs) if (s.getBoundingClientRect().top < window.innerHeight * 0.35) cur = s.id;
    stSec.textContent = cur;
  }
  window.addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
  window.addEventListener("resize", update, { passive: true });
  update();

  /* ---- Keyboard: 1–9 jump to a section, e expands/collapses all ---- */
  document.addEventListener("keydown", e => {
    if (e.metaKey || e.ctrlKey || e.altKey || /input|textarea|select/i.test(e.target.tagName)) return;
    if (/^[1-9]$/.test(e.key)) {
      const s = secs[+e.key - 1]; if (!s) return;
      s.open = true; s.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
      $("summary", s).focus({ preventScroll: true });
    } else if (e.key === "e" && secs.length) {
      const anyOpen = secs.some(s => s.open);
      secs.forEach(s => { s.open = !anyOpen; });
      update();
    }
  });
})();
