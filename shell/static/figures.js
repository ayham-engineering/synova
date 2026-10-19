/* Figure behaviour (DESIGN.md section 4): Engine 1's time course plays in
 * along the time axis and can be replayed, and a result's cells and rows
 * arrive in rank order. Built on the Web Animations API. A reader who
 * asked for reduced motion sees the final figure at once and gets no
 * replay button.
 *
 * The readout beside the chart only ever shows a computed sample point:
 * it reads the same rows the data table beneath the chart lists, and never
 * an interpolated value. No number is animated.
 */
(function () {
  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
    else fn();
  }

  ready(function () {
    var M = window.synovaMotion;
    if (!M || !M.allowed()) return;
    var play = M.play;

    // ---- the form: each ruler's requested range draws in ----------------
    document.querySelectorAll(".ruler").forEach(function (svg, i) {
      var mine = svg.querySelector(".mine, .mine-out");
      if (mine) {
        var w = parseFloat(mine.getAttribute("width"));
        play(mine, [{ width: "0px" }, { width: w + "px" }], { duration: 1000, delay: 600 + i * 150, easing: "cubic-bezier(0.16, 1, 0.3, 1)" });
      }
      svg.querySelectorAll(".cited, .cited-text").forEach(function (el) {
        play(el, [{ opacity: 0 }, { opacity: 1 }], { duration: 600, delay: 500 + i * 150 });
      });
    });

    // ---- a refusal opens beside its field ------------------------------
    var error = document.querySelector(".field-error");
    if (error) play(error, [{ opacity: 0, transform: "translateY(-8px)" }, { opacity: 1, transform: "translateY(0)" }], { duration: 500, delay: 300 });

    // ---- a result: cells, then rows, in rank order ---------------------
    var cells = [].slice.call(document.querySelectorAll("[data-cell]"));
    cells.sort(function (a, b) { return +a.getAttribute("data-rank") - +b.getAttribute("data-rank"); });
    cells.forEach(function (el, i) {
      play(el, [{ opacity: 0, transform: "scale(0.7)" }, { opacity: 1, transform: "scale(1)" }], { duration: 500, delay: 200 + i * 45, easing: "cubic-bezier(0.16, 1, 0.3, 1)" });
    });
    document.querySelectorAll("#condition-ranking tbody tr").forEach(function (el, i) {
      play(el, [{ opacity: 0, transform: "translateX(-10px)" }, { opacity: 1, transform: "translateX(0)" }], { duration: 350, delay: 400 + i * 25 });
    });

    // ---- the time course -------------------------------------------------
    var fig = document.querySelector("[data-tc]");
    if (!fig) return;
    var clip = fig.querySelector("[data-clip]");
    var head = fig.querySelector("[data-play]");
    var labels = [].slice.call(fig.querySelectorAll("[data-label]"));
    var replay = fig.querySelector("[data-replay]");
    var left = parseFloat(fig.getAttribute("data-plot-left"));
    var right = parseFloat(fig.getAttribute("data-plot-right"));
    var duration = parseFloat(fig.getAttribute("data-duration"));
    var full = parseFloat(clip.getAttribute("data-width"));
    var span = right - left;
    var DURATION = 4800;
    // Each sample is read from the table by column key, never by position.
    var sample = [].slice.call(document.querySelectorAll("#time-course-table tbody tr")).map(function (tr) {
      var row = {};
      [].slice.call(tr.cells).forEach(function (td) { row[td.getAttribute("data-column-key")] = td.textContent.trim(); });
      return row;
    });
    var fields = { time: "time_hours", sugar_g_per_l: "sugar_g_per_l", ethanol_g_per_l: "ethanol_g_per_l", biomass_g_per_l: "biomass_g_per_l", glycerol_g_per_l: "glycerol_g_per_l" };
    var shown = -1;
    var running = null;

    function showSample(index) {
      if (index === shown || !sample[index]) return;
      shown = index;
      Object.keys(fields).forEach(function (key) {
        var el = fig.querySelector('[data-r="' + key + '"]');
        if (el) el.textContent = sample[index][fields[key]];
      });
    }

    function start() {
      if (running) { running.cancel(); }
      head.style.opacity = "1";
      labels.forEach(function (el) { el.style.opacity = "0"; });
      showSample(0);
      // The clip widens along the time axis and the playhead keeps pace;
      // the readout steps through the table's own rows.
      var reveal = clip.animate([{ width: "3px" }, { width: (span + 3 + (left - 50)) + "px" }], { duration: DURATION, easing: "linear", fill: "forwards" });
      var sweep = head.animate([{ transform: "translateX(" + (left - right) + "px)" }, { transform: "translateX(0)" }], { duration: DURATION, easing: "linear", fill: "forwards" });
      running = reveal;
      function frame() {
        if (running !== reveal) return;
        var t = (reveal.currentTime || 0) / DURATION;
        var hours = Math.min(1, t) * duration;
        var i = 0;
        while (i < sample.length - 1 && parseFloat(sample[i + 1].time_hours) <= hours) i++;
        showSample(i);
        if (t < 1) requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
      reveal.finished.then(function () {
        if (running !== reveal) return;
        // Clear first: a frame still queued must not read the cancelled
        // animation's missing time as hour zero.
        running = null;
        reveal.cancel(); sweep.cancel();
        clip.style.width = full + "px";
        head.style.opacity = "0";
        showSample(sample.length - 1);
        labels.forEach(function (el, i) {
          play(el, [{ opacity: 0 }, { opacity: 1 }], { duration: 500, delay: i * 120 });
        });
      }, function () {});
    }

    if (replay) {
      replay.hidden = false;
      replay.addEventListener("click", start);
    }
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        if (entries[0].isIntersecting) { io.disconnect(); start(); }
      }, { threshold: 0.35 });
      io.observe(fig);
    } else {
      start();
    }
  });
})();
