// montage-studio runtime helpers for HyperFrames compositions. Deterministic: no clocks, no random.
// Every helper adds tweens to the paused root timeline at absolute times (seconds).
window.S = (function () {
  const E = {
    fade: [{ opacity: 0 }, { opacity: 1, ease: "power1.out" }],
    rise: [{ opacity: 0, y: 70 }, { opacity: 1, y: 0, ease: "power3.out" }],
    drop: [{ opacity: 0, y: -60, scale: 1.08 }, { opacity: 1, y: 0, scale: 1, ease: "power3.out" }],
    pop: [{ opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1, ease: "back.out(2.2)" }],
    slam: [{ opacity: 0, scale: 1.6 }, { opacity: 1, scale: 1, ease: "power4.out" }],
    zoom: [{ opacity: 0, scale: 0.7 }, { opacity: 1, scale: 1, ease: "power3.out" }],
    blur: [{ opacity: 0, filter: "blur(18px)" }, { opacity: 1, filter: "blur(0px)", ease: "power2.out" }],
    "slide-l": [{ opacity: 0, x: -900 }, { opacity: 1, x: 0, ease: "power3.out" }],
    "slide-r": [{ opacity: 0, x: 900 }, { opacity: 1, x: 0, ease: "power3.out" }],
    "slide-u": [{ opacity: 0, y: 900 }, { opacity: 1, y: 0, ease: "power3.out" }],
    "slide-d": [{ opacity: 0, y: -900 }, { opacity: 1, y: 0, ease: "power3.out" }],
    wipe: [{ clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0% 0 0)", ease: "power2.inOut" }],
    "wipe-u": [{ clipPath: "inset(100% 0 0 0)" }, { clipPath: "inset(0% 0 0 0)", ease: "power2.inOut" }],
    ghostpop: [{ opacity: 0.14, scale: 0.9 }, { opacity: 1, scale: 1, ease: "back.out(2.2)" }],
    none: [{ opacity: 1 }, { opacity: 1 }],
  };
  function enter(tl, sel, kind, t, dur) {
    const e = E[kind] || E.fade;
    tl.fromTo(sel, Object.assign({}, e[0]), Object.assign({ duration: dur || 0.45 }, e[1]), t);
  }
  function exit(tl, sel, t, dur) { tl.to(sel, { opacity: 0, duration: dur || 0.3, ease: "power1.in" }, t); }
  // per-word stagger: children .w appear one after another (or at given absolute times)
  function words(tl, sel, kind, times, dur) {
    const els = document.querySelectorAll(sel + " .w");
    els.forEach((el, i) => enter(tl, el, kind, times[Math.min(i, times.length - 1)], dur || 0.3));
  }
  // count a number up inside an element: fmt = {dec, comma, prefix, suffix}
  function count(tl, sel, to, t, dur, fmt) {
    const el = document.querySelector(sel), o = { v: 0 };
    const show = (v) => {
      let s = v.toFixed(fmt.dec || 0);
      if (fmt.comma) s = s.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
      el.textContent = (fmt.prefix || "") + s + (fmt.suffix || "");
    };
    show(0);
    tl.to(o, { v: to, duration: dur || 1, ease: "power2.out", onUpdate: () => show(o.v) }, t);
    tl.call(() => show(to), null, t + (dur || 1));
  }
  // draw an SVG stroke (path, line, circle) from 0 to full length
  function draw(tl, sel, t, dur) {
    document.querySelectorAll(sel).forEach((p) => {
      const L = p.getTotalLength ? p.getTotalLength() : 1000;
      p.style.strokeDasharray = L; p.style.strokeDashoffset = L;
      tl.to(p, { strokeDashoffset: 0, duration: dur || 0.7, ease: "power2.inOut" }, t);
    });
  }
  // typewriter: reveal characters of .typed
  function type(tl, sel, t, cps) {
    const el = document.querySelector(sel), full = el.textContent, o = { n: 0 };
    el.textContent = "";
    tl.to(o, { n: full.length, duration: full.length / (cps || 28), ease: "none",
      onUpdate: () => (el.textContent = full.slice(0, Math.round(o.n))) }, t);
  }
  // highlighter sweep across .hl spans
  function highlight(tl, sel, t, dur) {
    tl.fromTo(sel, { backgroundSize: "0% 100%" }, { backgroundSize: "100% 100%", duration: dur || 0.45, ease: "power2.out" }, t);
  }
  // grow bars (scaleY from bottom) / pie arcs (stroke) / line (draw)
  function bars(tl, sel, t, stagger, dur) {
    document.querySelectorAll(sel).forEach((b, i) =>
      tl.fromTo(b, { scaleY: 0 }, { scaleY: 1, duration: dur || 0.6, ease: "power3.out", transformOrigin: "50% 100%" }, t + i * (stagger || 0.12)));
  }
  function camera(tl, sel, from, to, t0, t1) {  // slow push / pan: [x%, y%, zoom]
    tl.fromTo(sel, { scale: from[2], xPercent: from[0], yPercent: from[1] },
      { scale: to[2], xPercent: to[0], yPercent: to[1], duration: Math.max(0.1, t1 - t0), ease: "sine.inOut" }, t0);
  }
  function kenburns(tl, sel, from, to, t0, t1) {
    tl.fromTo(sel, { scale: from[0], xPercent: from[1], yPercent: from[2] },
      { scale: to[0], xPercent: to[1], yPercent: to[2], duration: Math.max(0.1, t1 - t0), ease: "none" }, t0);
  }
  // scene transitions on the incoming (inn) and outgoing (out) scene containers
  function transition(tl, kind, out, inn, t, d) {
    const W = { duration: d, ease: "power3.inOut" };
    if (kind === "slide") { tl.fromTo(inn, { xPercent: 100 }, Object.assign({ xPercent: 0 }, W), t); if (out) tl.to(out, Object.assign({ xPercent: -35, opacity: 0.4 }, W), t); }
    else if (kind === "slide-up") { tl.fromTo(inn, { yPercent: 100 }, Object.assign({ yPercent: 0 }, W), t); if (out) tl.to(out, Object.assign({ yPercent: -30 }, W), t); }
    else if (kind === "whip") { tl.fromTo(inn, { xPercent: 100, filter: "blur(24px)" }, { xPercent: 0, filter: "blur(0px)", duration: d, ease: "expo.out" }, t); if (out) tl.to(out, { xPercent: -100, filter: "blur(24px)", duration: d, ease: "expo.in" }, t); }
    else if (kind === "zoom") { tl.fromTo(inn, { scale: 0.55, opacity: 0 }, { scale: 1, opacity: 1, duration: d, ease: "power3.out" }, t); if (out) tl.to(out, { scale: 2.6, opacity: 0, duration: d, ease: "power3.in" }, t); }
    else if (kind === "push") { tl.fromTo(inn, { yPercent: -100 }, Object.assign({ yPercent: 0 }, W), t); if (out) tl.to(out, Object.assign({ yPercent: 100 }, W), t); }
    else if (kind === "flash") { tl.fromTo(inn, { opacity: 0 }, { opacity: 1, duration: 0.01 }, t + d / 2); tl.fromTo("#flash", { opacity: 0 }, { opacity: 1, duration: d / 2, ease: "power2.in" }, t); tl.to("#flash", { opacity: 0, duration: d, ease: "power2.out" }, t + d / 2); }
    else if (kind === "fade" || kind === "dissolve") { tl.fromTo(inn, { opacity: 0 }, { opacity: 1, duration: d, ease: "none" }, t); }
    else { tl.fromTo(inn, { opacity: 0 }, { opacity: 1, duration: 0.01 }, t + d / 2); }  // cut
  }
  return { enter, exit, words, count, draw, type, highlight, bars, camera, kenburns, transition };
})();
