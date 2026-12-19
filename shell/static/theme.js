/* Light by default; dark only when the reader presses the toggle in the
 * header (DESIGN.md section 2). Loaded in <head> so the choice is applied
 * before the page paints. */
(function () {
  var key = "synova-theme";
  var root = document.documentElement;
  try {
    if (localStorage.getItem(key) === "dark") root.classList.add("dark");
  } catch (error) { /* storage blocked: stay light */ }

  document.addEventListener("DOMContentLoaded", function () {
    var toggle = document.getElementById("theme-toggle");
    if (!toggle) return;
    function show() {
      var dark = root.classList.contains("dark");
      toggle.setAttribute("aria-pressed", dark ? "true" : "false");
    }
    show();
    toggle.addEventListener("click", function () {
      root.classList.toggle("dark");
      var chosen = root.classList.contains("dark") ? "dark" : "light";
      try { localStorage.setItem(key, chosen); } catch (error) { /* not kept */ }
      show();
    });
  });
})();
