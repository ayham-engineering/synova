/* Motion that explains, never decorates (DESIGN.md section 4).
 *
 * Built on the Web Animations API (element.animate) and
 * IntersectionObserver: there is no animation library. Everything that
 * moves runs only when the reader has not asked for reduced motion. A
 * reader who has asked for it gets every element in its final state at
 * once, because the "motion" class that hides things before they are
 * revealed is never added for them.
 *
 * No number is ever animated: every value is in the DOM from the start.
 */
(function () {
  var root = document.documentElement;
  var query = window.matchMedia("(prefers-reduced-motion: no-preference)");
  var HIDDEN = "[data-rise],[data-card],[data-reveal],[data-notice],[data-panel],[data-lane],.end-label";

  function allowed() { return query.matches; }

  // The stylesheet hides revealable elements only while this class is on.
  if (allowed()) root.classList.add("motion");

  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
    else fn();
  }

  // Play keyframes, then keep the final state as real style and drop the
  // animation, so nothing depends on an animation staying alive.
  function play(el, frames, options) {
    if (!allowed() || !el.animate || el.dataset.moved) return null;
    el.dataset.moved = "1";
    var animation = el.animate(frames, Object.assign({ fill: "both", easing: "cubic-bezier(0.16, 1, 0.3, 1)" }, options));
    animation.finished.then(function () {
      try { animation.commitStyles(); } catch (e) { /* element detached */ }
      animation.cancel();
    }, function () { /* cancelled */ });
    return animation;
  }

  function show(els) {
    [].slice.call(els).forEach(function (el) { el.style.opacity = "1"; });
  }

  // Reveal elements as they scroll into view, in reading order.
  function revealOnView(selector, step) {
    var els = [].slice.call(document.querySelectorAll(selector));
    if (!els.length) return;
    if (!("IntersectionObserver" in window)) { show(els); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry, i) {
        if (!entry.isIntersecting) return;
        io.unobserve(entry.target);
        play(entry.target, [
          { opacity: 0, transform: "translateY(28px)" },
          { opacity: 1, transform: "translateY(0)" },
        ], { duration: 800, delay: i * (step || 0) });
      });
    }, { threshold: 0.1 });
    els.forEach(function (el) { io.observe(el); });
  }

  function stagger(els, frames, options, each, base) {
    [].slice.call(els).forEach(function (el, i) {
      play(el, frames, Object.assign({}, options, { delay: (base || 0) + i * each }));
    });
  }

  function run() {
    // A refusal moves keyboard focus to the field it is about. That is
    // behaviour, not motion, so it applies whatever the preference. It does
    // not scroll: the Engine 1 notice stays in view, and a link beside the
    // heading takes the reader to the reason.
    var invalid = document.querySelector('[aria-invalid="true"]');
    if (invalid) invalid.focus({ preventScroll: true });

    if (!allowed()) return;

    // Safety net: if anything below fails, nothing stays hidden.
    setTimeout(function () { show(document.querySelectorAll(HIDDEN)); }, 10000);

    var rule = document.querySelector("[data-rule]:not([data-moved])");
    if (rule) {
      rule.style.transformOrigin = "left center";
      play(rule, [{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: 1200, easing: "cubic-bezier(0.87, 0, 0.13, 1)" });
    }

    stagger(document.querySelectorAll("[data-word]"),
      [{ transform: "translateY(115%)" }, { transform: "translateY(0)" }], { duration: 950 }, 70, 150);

    stagger(document.querySelectorAll("[data-rise]"),
      [{ opacity: 0, transform: "translateY(24px)" }, { opacity: 1, transform: "translateY(0)" }], { duration: 800 }, 90, 400);

    // The Engine 1 notice only fades: it is a disclosure and never moves.
    var notice = document.querySelector("[data-notice]");
    if (notice) play(notice, [{ opacity: 0 }, { opacity: 1 }], { duration: 500, delay: 100 });

    stagger(document.querySelectorAll("[data-card]"),
      [{ opacity: 0, transform: "translateY(48px)" }, { opacity: 1, transform: "translateY(0)" }], { duration: 1000 }, 120, 800);

    document.querySelectorAll("[data-step]").forEach(function (el, i) {
      el.style.transformOrigin = "left center";
      play(el, [{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: 500, delay: 1300 + i * 120, easing: "ease-out" });
    });

    stagger(document.querySelectorAll("[data-panel]"),
      [{ opacity: 0, transform: "translateY(20px)" }, { opacity: 1, transform: "translateY(0)" }], { duration: 800 }, 0, 300);

    // Sparkline: the lines draw in along the time axis.
    document.querySelectorAll("[data-draw]").forEach(function (path, i) {
      var dashed = getComputedStyle(path).strokeDasharray !== "none";
      if (dashed) {
        play(path, [{ opacity: 0 }, { opacity: 1 }], { duration: 1000, delay: 1900 + i * 200 });
      } else {
        var length = path.getTotalLength();
        // Not committed: once drawn the path returns to its own solid stroke.
        var animation = path.animate(
          [{ strokeDasharray: length, strokeDashoffset: length }, { strokeDasharray: length, strokeDashoffset: 0 }],
          { duration: 1800, delay: 1200, easing: "cubic-bezier(0.65, 0, 0.35, 1)", fill: "backwards" });
        animation.finished.then(function () { animation.cancel(); }, function () {});
      }
    });

    revealOnView("[data-reveal]");
    revealOnView("[data-lane]", 200);
  }

  ready(run);

  // If the reader asks for reduced motion while the page is open, finish
  // everything at once and show what was waiting.
  query.addEventListener("change", function () {
    if (allowed()) { root.classList.add("motion"); return; }
    root.classList.remove("motion");
    document.getAnimations().forEach(function (a) { a.finish(); });
    show(document.querySelectorAll(HIDDEN));
  });

  // Shared with the page scripts (figures.js).
  // `run` is called again when a page script swaps in the next step.
  window.synovaMotion = { allowed: allowed, play: play, stagger: stagger, show: show, run: run };
})();
