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

  function go(path, present) {
    var url = new URL(path, window.location.origin);
    if (present) url.searchParams.set("present", "1");
    window.location.assign(url.toString());
  }

  function leave() {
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
