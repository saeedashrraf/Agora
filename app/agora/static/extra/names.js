// Name check: a box for a name says, as you type, which of the glossary's rules the name breaks.
window.agoraAfter = window.agoraAfter || [];
window.agoraAfter.push(function (root) {
  root.querySelectorAll("input[data-name-check]").forEach(function (box) {
    if (box.dataset.checking) return;
    box.dataset.checking = "1";
    var note = document.createElement("p"), timer = null;
    note.className = "note namecheck";
    note.setAttribute("aria-live", "polite");
    note.hidden = true;
    var form = box.closest("form");                 // under the box; in a one-line form, on a line of its own at its end
    if (form && form.classList.contains("inline")) form.appendChild(note); else box.insertAdjacentElement("afterend", note);
    box.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        fetch("/names/check?name=" + encodeURIComponent(box.value)).then(function (r) { return r.json(); }).then(function (got) {
          note.hidden = !got.problems.length;
          note.innerHTML = "";
          if (!got.problems.length) return;
          note.append("Glossary: " + got.problems.join("; ") + ".");
          if (got.better) {
            var take = document.createElement("button");
            take.type = "button"; take.className = "dia-btn namebetter"; take.textContent = "Use “" + got.better + "”";
            take.addEventListener("click", function () { box.value = got.better; box.dispatchEvent(new Event("input")); });
            note.append(" ", take);
          }
          var link = document.createElement("a");
          link.href = "/glossary"; link.textContent = "Rules"; note.append(" ", link);
        });
      }, 250);
    });
  });
  var find = root.querySelector(".gfind");
  if (find && !find.dataset.on) {
    find.dataset.on = "1";
    find.addEventListener("input", function () {
      var q = find.value.toLowerCase();
      document.querySelectorAll(".gtable tbody tr").forEach(function (tr) { tr.hidden = q && tr.textContent.toLowerCase().indexOf(q) < 0; });
    });
  }
});
