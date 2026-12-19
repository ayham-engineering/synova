/* Presentation mode (DESIGN.md section 6): a guided demo of five screens.
 *
 * The mode lives in the address: present=1. The server reads it, marks the
 * page with html.present and, on Engine 1 and Engine 2, opens with the example
 * already run. This script handles the keys:
 *   - P turns the mode on (and off);
 *   - while presenting, the right arrow and Space go to the next screen, the
 *     left arrow to the previous one, and Esc leaves the mode.
 * The five screens, in order: Overview, Engine 1, Engine 2, Strain
 * comparison, Lab data.
 */
(function () {
  "use strict";

  var SCREENS = ["/", "/engine1/", "/engine2/", "/strain-comparison/", "/lab-data/"];
  var root = document.documentElement;
  var presenting = root.classList.contains("present");

  function typingInto(target) {
    if (!target) return false;
    var tag = target.tagName;
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target.isContentEditable;
  }

  // GSAP (vendored, loaded only in this mode) brings the first screen in.
  // With reduced motion, or without GSAP, it just appears.
  var gsap = window.gsap;
  var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  // The entrance plays once, on the first screen of a presentation; the
  // later screens appear at once. Leaving the mode resets it.
  var seen = false;
  try { seen = sessionStorage.getItem("synova-stage-seen") === "1"; } catch (error) { /* not kept */ }
  var moving = presenting && gsap && !still && !seen;
  try {
    if (presenting) sessionStorage.setItem("synova-stage-seen", "1");
    else sessionStorage.removeItem("synova-stage-seen");
  } catch (error) { /* not kept */ }

  function enter() {
    var panel = "#result, .workspace, #strain-heatmap";
    var tl = gsap.timeline({ defaults: { ease: "power3.out", duration: 0.7 } });
    tl.from("#present-progress .now i", { scaleX: 0, transformOrigin: "left center", duration: 0.8 }, 0)
      .from(".page-title h1", { y: 56, opacity: 0, duration: 0.8 }, 0.05)
      .from(".page-title > :not(h1)", { y: 24, opacity: 0, stagger: 0.08 }, 0.25);
    if (document.querySelector(".tool-row")) {
      tl.from(".tool-row", { x: -48, opacity: 0, stagger: 0.12 }, 0.4);
    }
    if (document.querySelector(panel)) {
      tl.from(panel, { y: 72, opacity: 0, scale: 0.97, duration: 0.8 }, 0.35);
    }
    if (document.querySelector("#ranked-genes tbody tr")) {
      tl.from("#ranked-genes tbody tr", { x: 40, opacity: 0, stagger: 0.07 }, 0.8);
    }
    if (document.querySelector(".hm .hc")) {
      tl.from(".hm .hc", { opacity: 0, scale: 0.4, stagger: { grid: "auto", from: "start", amount: 1 } }, 0.7);
    }
    if (document.querySelector(".upload-list li")) {
      tl.from(".upload-list li", { y: 32, opacity: 0, stagger: 0.1 }, 0.45);
    }
  }

  if (moving) {
    gsap.set("#page-content", { opacity: 1 });
    enter();
  }
  root.classList.remove("stage-pending");

  function go(path, present) {
    var url = new URL(path, window.location.origin);
    if (present) url.searchParams.set("present", "1");
    window.location.assign(url.toString());
  }

  function leave() {
    try { sessionStorage.removeItem("synova-stage-seen"); } catch (error) { /* not kept */ }
    var url = new URL(window.location.href);
    url.searchParams.delete("present");
    url.hash = "";
    window.location.assign(url.toString());
  }

  document.addEventListener("keydown", function (event) {
    var plainKey = !event.ctrlKey && !event.metaKey && !event.altKey;
    if (!plainKey || typingInto(event.target)) return;

    if (!presenting) {
      if (event.key === "p" || event.key === "P") go(window.location.pathname, true);
      return;
    }

    var counter = document.getElementById("present-counter");
    var screen = counter ? Number(counter.getAttribute("data-screen")) : 0;

    if (event.key === "Escape" || event.key === "p" || event.key === "P") {
      event.preventDefault();
      leave();
    } else if (screen && (event.key === "ArrowRight" || event.key === " ")) {
      event.preventDefault();
      if (screen < SCREENS.length) go(SCREENS[screen], true);
    } else if (screen && event.key === "ArrowLeft") {
      event.preventDefault();
      if (screen > 1) go(SCREENS[screen - 2], true);
    }
  });
})();
