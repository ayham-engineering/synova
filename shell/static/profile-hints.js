/* Strain comparison: show a process profile's hints as soon as the profile
 * changes, without waiting for Compare. Progressive enhancement: the server
 * renders the same hints, summary, status and notes for the profile in the
 * URL, so with no script the page works and says hints need Compare.
 * Every text is set with textContent; nothing is parsed as HTML.
 */
(function () {
  var select = document.getElementById("profile");
  var form = document.getElementById("comparison-form");
  if (!select || !form) return;
  var data;
  try { data = JSON.parse(form.getAttribute("data-profiles")); } catch (e) { return; }

  var summary = document.getElementById("profile-hints");
  var status = document.getElementById("profile-status");
  var notes = document.getElementById("profile-notes");

  function apply() {
    var profile = data[select.value];
    if (!profile) return;
    summary.textContent = profile.summary;
    if (profile.status) {
      status.textContent = "Validation status: " + profile.status +
        ". Hints flag conditions; every condition stays selectable.";
      status.hidden = false;
    } else {
      status.textContent = "";
      status.hidden = true;
    }
    notes.textContent = "";
    profile.notes.forEach(function (n) {
      var li = document.createElement("li");
      li.appendChild(document.createTextNode(n.note + " "));
      var small = document.createElement("small");
      small.textContent = "Source: " + n.source;
      li.appendChild(small);
      notes.appendChild(li);
    });
    notes.hidden = profile.notes.length === 0;
    document.querySelectorAll("[data-hint-for]").forEach(function (slot) {
      var hint = profile.hints[slot.getAttribute("data-hint-for")];
      if (hint) {
        slot.textContent = hint.hint + " (" + hint.label + ")";
        slot.title = hint.rationale;
        slot.hidden = false;
      } else {
        slot.textContent = "";
        slot.removeAttribute("title");
        slot.hidden = true;
      }
    });
  }

  select.addEventListener("change", apply);
  apply(); // also drops the "only after Compare" wording, which is false with the script
})();
