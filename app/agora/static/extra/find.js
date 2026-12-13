/* Find: Ctrl+K (or Cmd+K), or / when not typing, opens a box. Arrow keys move, Enter opens, Esc closes. */
(function () {
  var box, input, list, timer, active = -1;
  function make() {
    box = document.createElement("dialog");
    box.className = "slab win finddlg";
    box.setAttribute("aria-label", "Find");
    box.innerHTML = '<form method="get" action="/find" role="search">' +
      '<input id="findq" name="q" type="search" autocomplete="off" placeholder="Find a name, or words that were said"' +
      ' role="combobox" aria-expanded="false" aria-controls="findlist" aria-autocomplete="list"></form>' +
      '<div id="findlist" role="listbox" aria-label="Found"></div>' +
      '<p class="fhelp"><kbd>↑</kbd> <kbd>↓</kbd> move · <kbd>Enter</kbd> open · <kbd>Esc</kbd> close</p>';
    document.body.appendChild(box);
    input = box.querySelector("input"); list = box.querySelector("#findlist");
    input.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(load, 150); });
    input.addEventListener("keydown", keys);
    box.addEventListener("click", function (e) { if (e.target === box) box.close(); });   // a click outside the box
  }
  function options() { return list.querySelectorAll('[role="option"]'); }
  function load() {
    var q = input.value;
    fetch("/find?part=1&q=" + encodeURIComponent(q)).then(function (r) { return r.text(); }).then(function (html) {
      if (q !== input.value) return;                                   // an older answer, after newer typing
      list.innerHTML = html; active = -1; move(0);
      input.setAttribute("aria-expanded", options().length ? "true" : "false");
    });
  }
  function move(by) {
    var all = options();
    if (!all.length) { input.removeAttribute("aria-activedescendant"); return; }
    active = Math.max(0, Math.min(all.length - 1, active + by));
    all.forEach(function (o, i) { o.setAttribute("aria-selected", i === active ? "true" : "false"); });
    input.setAttribute("aria-activedescendant", all[active].id);
    all[active].scrollIntoView({ block: "nearest" });
  }
  function keys(e) {
    if (e.key === "ArrowDown") { e.preventDefault(); move(1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
    else if (e.key === "Enter" && options()[active]) { e.preventDefault(); location.href = options()[active].href; }
  }
  function open() {
    if (!box) make();
    if (!box.open) box.showModal();
    input.select(); load();
  }
  function typing(el) {
    return el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName));
  }
  document.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "k") { e.preventDefault(); open(); }
    else if (e.key === "/" && !e.ctrlKey && !e.metaKey && !typing(e.target) && !document.querySelector("dialog[open]")) { e.preventDefault(); open(); }
  });
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-find]");
    if (b) { e.preventDefault(); open(); }
  });
  function opened() {                                   // a subtask reached by its link opens
    var m = /^#sub(\d+)$/.exec(location.hash), li = m && document.getElementById("sub" + m[1]);
    var d = li && li.querySelector("details");
    if (d) d.open = true;
  }
  window.addEventListener("hashchange", opened);
  (window.agoraAfter = window.agoraAfter || []).push(opened);
})();
