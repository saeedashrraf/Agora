// One message box: a ticked line of a say-back joins the message box, with a box for a comment under it.
// Send carries the free text and every ticked line with its comment; Expand asks for more on the ticked lines.
(function () {
  function form() { return document.getElementById("compose"); }
  function held(f) { return Array.prototype.map.call(f.querySelectorAll(".tick-note"), function (n) { return n.dataset.line; }); }
  function sync() {
    var f = form();
    if (!f) return;
    var lines = held(f);
    document.querySelectorAll("input.tick").forEach(function (c) { c.checked = lines.indexOf(c.dataset.line) >= 0; });
    f.classList.toggle("has-ticks", lines.length > 0);
  }
  function add(f, line) {
    var n = document.createElement("div");
    n.className = "tick-note";
    n.dataset.line = line;
    var q = document.createElement("p");
    q.className = "quote";
    q.appendChild(document.createElement("span")).textContent = line;
    var hid = document.createElement("input");
    hid.type = "hidden"; hid.name = "line"; hid.value = line;
    var note = document.createElement("textarea");
    note.name = "note"; note.rows = 2; note.placeholder = "Your comment"; note.setAttribute("aria-label", "Your comment");
    var rm = document.createElement("button");
    rm.type = "button"; rm.className = "untick"; rm.textContent = "\u00d7";
    rm.setAttribute("aria-label", "Remove"); rm.title = "Remove";
    rm.addEventListener("click", function () { n.remove(); sync(); });
    q.appendChild(rm);
    n.append(q, hid, note);
    f.querySelector(".ticked").appendChild(n);
    note.focus();
  }
  document.addEventListener("change", function (e) {
    var c = e.target;
    if (!c.classList || !c.classList.contains("tick")) return;
    var f = form();
    if (!f) return;
    var have = Array.prototype.find.call(f.querySelectorAll(".tick-note"), function (n) { return n.dataset.line === c.dataset.line; });
    if (c.checked && !have) add(f, c.dataset.line);
    if (!c.checked && have) have.remove();
    sync();
  });
  // A ticked line needs a comment, unless the lines are sent to be expanded.
  document.addEventListener("htmx:confirm", function (e) {
    var f = form();
    if (!f || e.target !== f) return;
    var by = e.detail.elt && e.detail.elt.value, fail = f.querySelector(".sendfail");
    var empty = by !== "expand" && Array.prototype.some.call(f.querySelectorAll(".tick-note textarea"), function (t) { return !t.value.trim(); });
    if (empty) { e.preventDefault(); fail.textContent = "Write a comment under each ticked line, or remove it."; fail.hidden = false; }
    else fail.hidden = true;
  });
  document.addEventListener("htmx:afterRequest", function (e) {
    var f = form();
    if (!f || e.detail.elt !== f) return;
    var fail = f.querySelector(".sendfail");
    if (e.detail.successful) { f.querySelector(".ticked").innerHTML = ""; fail.hidden = true; sync(); }
    else if (e.detail.xhr) {
      var said = "";
      try { said = JSON.parse(e.detail.xhr.responseText).detail; } catch (x) {}
      fail.textContent = said || "It was not sent. Try again."; fail.hidden = false;
    }
  });
  window.agoraAfter = window.agoraAfter || [];
  window.agoraAfter.push(sync);
})();
