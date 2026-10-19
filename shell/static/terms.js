/* Explanations (DESIGN.md section 3): a label, tag or term opens its
 * one-line explanation on tap or click as well as on hover and keyboard
 * focus, closes it on Escape or a tap elsewhere, and keeps it on screen.
 * Without this script hover and focus still work. No animation. */
(function () {
  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
    else fn();
  }

  ready(function () {
    var all = [].slice.call(document.querySelectorAll("[data-explain]"));

    function closeAll(except) {
      all.forEach(function (el) {
        if (el !== except) el.classList.remove("open");
      });
    }

    // Keep the explanation inside the window: near the right edge it opens
    // leftwards instead.
    function place(el) {
      el.classList.remove("align-end");
      var body = el.querySelector(".explain-body");
      if (!body) return;
      var box = body.getBoundingClientRect();
      if (box.right > window.innerWidth - 16) el.classList.add("align-end");
    }

    all.forEach(function (el) {
      var trigger = el.querySelector(".explain-trigger");
      if (!trigger) return;
      el.addEventListener("mouseenter", function () { el.classList.remove("dismissed"); place(el); });
      trigger.addEventListener("focus", function () { el.classList.remove("dismissed"); place(el); });
      trigger.addEventListener("click", function (event) {
        event.stopPropagation();
        var opening = !el.classList.contains("open");
        closeAll(el);
        el.classList.remove("dismissed");
        el.classList.toggle("open", opening);
        if (opening) place(el);
      });
    });

    document.addEventListener("click", function () { closeAll(null); });
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") return;
      all.forEach(function (el) {
        el.classList.remove("open");
        el.classList.add("dismissed");
      });
    });
  });
})();
