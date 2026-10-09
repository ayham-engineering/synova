/* Engine 2's working UI: the path choice, file upload and example file,
 * contrast selection, reference confirmation, role assignment and
 * results. It wires the existing server-rendered pages to the existing
 * endpoints; it adds no analysis and infers nothing: no role, contrast or
 * reference is ever chosen for the reader.
 *
 * Each step page is real HTML from the server. This script sends the
 * reader's choice to the endpoint named by the form's data-action (or the
 * upload endpoint) and shows what comes back.
 */
(function () {
  // Engine 2 is mounted under /engine2 in the shell and at / standalone.
  var base = /^\/engine2(\/|$)/.test(location.pathname) ? "/engine2" : "";
  var EXAMPLE_FLAG = "synovaExampleFile";

  function ready(fn) {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn);
    else fn();
  }

  // Show the next step: its page content replaces this one in place, so
  // the scripts and the header stay, and the motion layer is asked to run
  // on what is new.
  function swapIn(html) {
    var next = new DOMParser().parseFromString(html, "text/html");
    var incoming = next.getElementById("page-content");
    var current = document.getElementById("page-content");
    if (!incoming || !current) {
      document.open();
      document.write(html);
      document.close();
      return;
    }
    document.title = next.title;
    current.replaceWith(incoming);
    window.scrollTo(0, 0);
    init();
    if (window.synovaMotion && window.synovaMotion.run) window.synovaMotion.run();
  }

  function remember(value) {
    try {
      if (value) sessionStorage.setItem(EXAMPLE_FLAG, "1");
      else sessionStorage.removeItem(EXAMPLE_FLAG);
    } catch (e) { /* storage unavailable: the note simply stays hidden */ }
  }

  function remembered() {
    try { return sessionStorage.getItem(EXAMPLE_FLAG) === "1"; } catch (e) { return false; }
  }

  function showError(el, text) {
    if (!el) return;
    el.textContent = "";
    var label = document.createElement("span");
    label.className = "status-label status-flagged";
    var mark = document.createElement("span");
    mark.className = "status-mark";
    mark.setAttribute("aria-hidden", "true");
    label.appendChild(mark);
    label.appendChild(document.createTextNode("Refused"));
    el.appendChild(label);
    el.appendChild(document.createTextNode(" " + text));
    el.hidden = false;
  }

  // A response is either a full HTML page (a rejection, a step, a result)
  // or a JSON error body; both are shown to the reader in words.
  function handle(response, errorEl) {
    var type = response.headers.get("content-type") || "";
    if (type.indexOf("text/html") !== -1) {
      return response.text().then(swapIn);
    }
    return response.json().then(function (body) {
      var detail = body.detail;
      if (Array.isArray(detail)) {
        detail = detail.map(function (item) { return item.msg || ""; }).filter(Boolean).join("; ");
      }
      showError(errorEl, typeof detail === "string" && detail ? detail : "The request was refused.");
    }, function () {
      showError(errorEl, "The request was refused (" + response.status + ").");
    });
  }

  function post(path, init, errorEl) {
    return fetch(base + path, init).then(function (response) { return handle(response, errorEl); }, function () {
      showError(errorEl, "The server could not be reached.");
    });
  }

  // ---------------------------------------------------------- upload page
  function upload() {
    var form = document.querySelector("[data-engine2-upload]");
    if (!form) return;
    var radios = [].slice.call(form.querySelectorAll('input[name="path"]'));
    var input = form.querySelector('input[type="file"]');
    var zone = form.querySelector("[data-dropzone]");
    var nameEl = form.querySelector("[data-file-name]");
    var hintEl = form.querySelector("[data-drop-hint]");
    var noteEl = form.querySelector("[data-example-note-text]");
    var submit = form.querySelector("[data-submit]");
    var exampleButton = form.querySelector("[data-example-button]");
    var errorEl = document.getElementById("upload-error");
    var defaultName = nameEl.textContent;

    function chosen() {
      return radios.filter(function (r) { return r.checked; })[0];
    }

    function syncPath() {
      var radio = chosen();
      if (!radio) return;
      hintEl.textContent = radio.getAttribute("data-hint");
      noteEl.textContent = radio.getAttribute("data-example-note");
      document.querySelectorAll("[data-path-steps]").forEach(function (list) {
        list.hidden = list.getAttribute("data-path-steps") !== radio.value;
      });
    }

    function syncFile() {
      var file = input.files && input.files[0];
      nameEl.textContent = file ? file.name : defaultName;
      submit.disabled = !file;
    }

    function send(file, isExample) {
      var radio = chosen();
      if (!radio) { showError(errorEl, "Choose which kind of file you are bringing."); return; }
      errorEl.hidden = true;
      submit.disabled = true;
      exampleButton.disabled = true;
      var data = new FormData();
      data.append("file", file, file.name);
      var navigating = false;
      fetch(base + radio.getAttribute("data-endpoint"), { method: "POST", body: data }).then(function (response) {
        var type = response.headers.get("content-type") || "";
        if (response.ok && type.indexOf("application/json") !== -1) {
          return response.json().then(function (body) {
            remember(isExample);
            navigating = true;
            var next = radio.value === "precomputed" ? "/contrasts" : "/checklist";
            location.assign(base + "/uploads/" + encodeURIComponent(body.upload_id) + next);
          });
        }
        return handle(response, errorEl);
      }, function () {
        showError(errorEl, "The server could not be reached.");
      }).then(function () {
        // After a successful upload the page is leaving: stay disabled so a
        // second click cannot upload twice.
        if (!navigating && document.body.contains(submit)) { exampleButton.disabled = false; syncFile(); }
      });
    }

    radios.forEach(function (r) { r.addEventListener("change", syncPath); });
    if (!chosen()) {
      var first = radios.filter(function (r) { return r.hasAttribute("data-default"); })[0];
      if (first) first.checked = true;
    }
    syncPath();
    input.addEventListener("change", syncFile);
    syncFile();

    ["dragenter", "dragover"].forEach(function (name) {
      zone.addEventListener(name, function (e) { e.preventDefault(); zone.setAttribute("data-over", "true"); });
    });
    ["dragleave", "drop"].forEach(function (name) {
      zone.addEventListener(name, function () { zone.removeAttribute("data-over"); });
    });
    zone.addEventListener("drop", function (e) {
      e.preventDefault();
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
        input.files = e.dataTransfer.files;
        syncFile();
      }
    });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var file = input.files && input.files[0];
      if (file) send(file, false);
    });

    exampleButton.addEventListener("click", function () {
      var radio = chosen();
      if (!radio) return;
      var name = radio.getAttribute("data-example");
      fetch("/static/examples/" + name).then(function (r) {
        if (!r.ok) throw new Error("missing example");
        return r.blob();
      }).then(function (blob) {
        send(new File([blob], name, { type: "text/csv" }), true);
      }, function () {
        showError(errorEl, "The example file could not be loaded.");
      });
    });
  }

  // ------------------------------------------------------- contrast step
  function contrast() {
    var form = document.querySelector('[data-engine2-step="contrast"]');
    if (!form) return;
    var errorEl = document.getElementById("step-error");
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var picked = form.querySelector('input[name="contrast"]:checked');
      if (!picked) { showError(errorEl, "Choose a contrast to continue."); return; }
      errorEl.hidden = true;
      post(form.getAttribute("data-action"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ contrast: picked.value }),
      }, errorEl);
    });
  }

  // ------------------------------------------------------- confirm step
  function confirmReference() {
    var form = document.querySelector('[data-engine2-step="confirm"]');
    if (!form) return;
    var box = form.querySelector('input[name="confirmed"]');
    var button = form.querySelector("[data-needs-confirm]");
    var errorEl = document.getElementById("step-error");
    function sync() { button.disabled = !box.checked; }
    box.addEventListener("change", sync);
    sync();
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!box.checked) return;
      errorEl.hidden = true;
      post(form.getAttribute("data-action"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ contrast: form.querySelector('input[name="contrast"]').value, confirmed: true }),
      }, errorEl);
    });
  }

  // --------------------------------------------------------- roles step
  function roles() {
    var form = document.querySelector('[data-engine2-step="roles"]');
    if (!form) return;
    var button = form.querySelector("[data-needs-roles]");
    var errorEl = document.getElementById("step-error");
    var tallyError = form.querySelector("[data-tally-error]");

    function current() {
      var out = {}, total = 0;
      form.querySelectorAll(".role-row").forEach(function (row) {
        var sample = row.querySelector('input[type="radio"]').name;
        total += 1;
        var picked = row.querySelector("input:checked");
        if (picked) out[sample] = picked.value;
      });
      return { roles: out, total: total };
    }

    function sync() {
      var now = current();
      var counts = { reference: 0, test: 0, excluded: 0 };
      Object.keys(now.roles).forEach(function (k) { counts[now.roles[k]] += 1; });
      Object.keys(counts).forEach(function (k) {
        var el = form.querySelector('[data-tally="' + k + '"]');
        if (el) el.textContent = counts[k];
      });
      var unassigned = now.total - Object.keys(now.roles).length;
      var message = "";
      if (unassigned) message = "— " + unassigned + " sample" + (unassigned === 1 ? "" : "s") + " still need a role";
      else if (counts.reference < 2) message = "— reference/control group has fewer than two samples (" + counts.reference + ")";
      else if (counts.test < 2) message = "— test/treatment group has fewer than two samples (" + counts.test + ")";
      tallyError.textContent = message;
      button.disabled = !!message;
    }

    form.addEventListener("change", sync);
    sync();
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (button.disabled) return;
      errorEl.hidden = true;
      post(form.getAttribute("data-action"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(current().roles),
      }, errorEl);
    });
  }

  // ---------------------------------------------------------- result page
  function result() {
    var note = document.getElementById("example-note");
    if (note && remembered()) note.hidden = false;
  }

  // Links back into the engine carry the shell's /engine2 mount in their
  // markup; point them at wherever this page is actually served.
  function links() {
    document.querySelectorAll("a[data-path]").forEach(function (a) {
      a.setAttribute("href", base + a.getAttribute("data-path"));
    });
  }

  function init() {
    links();
    upload();
    contrast();
    confirmReference();
    roles();
    result();
  }

  ready(init);
})();
