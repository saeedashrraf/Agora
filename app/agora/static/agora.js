// A few lines of JavaScript; everything else is plain pages.

// Live parts. A part names an events address and the address of its own
// fresh copy. One line is opened per events address; when the program says
// something changed, every part on that line fetches its fresh copy.
// Changes arriving close together are fetched once, and a tab you are not
// looking at holds no line open: Chrome allows only six per site, so idle tabs
// must not make the next page wait. It catches up when you come back to it.
var lines = {};

// Bring a live part up to date without rebuilding it: what is unchanged stays
// as it is (so text being typed, focus, and open menus are kept), what is new
// is added, what changed is replaced, and what is gone is removed.
function morph(old, fresh, all) {
  var a = old.firstChild, b = fresh.firstChild;
  while (b) {
    var nextB = b.nextSibling;
    if (!a) { old.appendChild(b); }
    else if (a.nodeType !== b.nodeType || a.nodeName !== b.nodeName || (a.id || "") !== (b.id || "")) {
      var later = b.id ? a.nextSibling : null;            // is it further down? then what lies between is gone
      while (later && !(later.nodeType === 1 && later.nodeName === b.nodeName && later.id === b.id)) later = later.nextSibling;
      if (later) { while (a !== later) { var drop = a; a = a.nextSibling; old.removeChild(drop); } continue; }
      old.insertBefore(b, a); b = nextB; continue;        // else it is new here
    }
    else if (a.nodeType === 1) {
      if (!a.isEqualNode(b)) {
        if (all || !a.hasAttribute("data-keep")) Array.prototype.slice.call(a.attributes).forEach(function (at) {
          if (!b.hasAttribute(at.name) && !(at.name === "open" && a.nodeName === "DETAILS")) a.removeAttribute(at.name);
        });
        if (all || !a.hasAttribute("data-keep")) Array.prototype.forEach.call(b.attributes, function (at) {
          if (a.getAttribute(at.name) !== at.value) a.setAttribute(at.name, at.value);
        });
        if (all || a.nodeName !== "TEXTAREA") morph(a, b, all);      // a text box keeps what is being typed
      }
      a = a.nextSibling;
    }
    else { if (a.nodeValue !== b.nodeValue) a.nodeValue = b.nodeValue; a = a.nextSibling; }
    b = nextB;
  }
  while (a) { var gone = a; a = a.nextSibling; old.removeChild(gone); }
}

// A short sound when a message arrives, another when something waits for you.
// It is on unless switched off in Settings for all projects (kept per device).
function counts(p) { return {said: p.querySelectorAll(".talkbox [id^=t], .turn").length, waits: p.querySelectorAll(".qrow, .endcard, .ask").length}; }
var sounder = null;
function tone(notes) {
  try {
    if (localStorage.getItem("agora-sound") === "off") return;
    sounder = sounder || new (window.AudioContext || window.webkitAudioContext)();
    notes.forEach(function (hz, i) {
      var osc = sounder.createOscillator(), vol = sounder.createGain(), at = sounder.currentTime + i * 0.13;
      osc.frequency.value = hz; osc.connect(vol); vol.connect(sounder.destination);
      vol.gain.setValueAtTime(0.0001, at); vol.gain.exponentialRampToValueAtTime(0.12, at + 0.02);
      vol.gain.exponentialRampToValueAtTime(0.0001, at + 0.12);
      osc.start(at); osc.stop(at + 0.13);
    });
  } catch (e) { /* no sound on this device */ }
}
function chime(before, after) {
  if (after.waits > before.waits) tone([523, 784]);
  else if (after.said > before.said) tone([660]);
}
document.addEventListener("change", function (e) {
  if (e.target.id !== "sound-switch") return;
  try { localStorage.setItem("agora-sound", e.target.checked ? "on" : "off"); } catch (x) {}
  if (e.target.checked) tone([660]);
});
// Each feature's own script (static/extra/*.js) adds a function here; each runs on the page
// and again on every part that is updated in place, so a feature lives in one file.
window.agoraAfter = window.agoraAfter || [];
function runAfter(root) { window.agoraAfter.forEach(function (f) { try { f(root || document); } catch (x) { console.log(x); } }); }
document.addEventListener("DOMContentLoaded", function () { runAfter(document); });
document.addEventListener("DOMContentLoaded", function () {
  var box = document.getElementById("sound-switch");
  try { if (box) box.checked = localStorage.getItem("agora-sound") !== "off"; } catch (x) {}
});

function refresh(url) {
  lines[url].parts.forEach(function (p) {
    if (p.querySelector("details.rm[open]")) return;  // a menu is open: leave it be
    fetch(p.dataset.refresh).then(function (r) { return r.ok ? r.text() : null; }).then(function (html) {
      if (html === null) return;
      var before = counts(p);
      var fresh = document.createElement("template");
      fresh.innerHTML = html;
      morph(p, fresh.content);
      chime(before, counts(p));
      toLabels();
      htmx.process(p);  // buttons in the fresh copy that post with HTMX
      if (p.matches("header.bar")) copyRunButtons();
      if (typeof calmTitles === "function") calmTitles();
      runAfter(p);
    });
  });
}
function openLine(url) {
  var entry = lines[url];
  if (entry.line) return;
  entry.line = new EventSource(url);
  entry.line.onmessage = function () {
    clearTimeout(entry.wait);
    entry.wait = setTimeout(function () { refresh(url); }, 400);
  };
}
document.querySelectorAll("[data-events]").forEach(function (part) {
  var url = part.dataset.events;
  if (!lines[url]) { lines[url] = {parts: []}; openLine(url); }
  lines[url].parts.push(part);
});
document.addEventListener("visibilitychange", function () {
  Object.keys(lines).forEach(function (url) {
    var entry = lines[url];
    if (document.hidden) { if (entry.line) { entry.line.close(); entry.line = null; } }
    else { openLine(url); refresh(url); }
  });
});
window.addEventListener("pagehide", function () {
  Object.keys(lines).forEach(function (url) { if (lines[url].line) lines[url].line.close(); });
});

// The look, from professional to bold, kept in this browser.
var look = document.getElementById("look");
if (look) {
  var now = getComputedStyle(document.documentElement).getPropertyValue("--b").trim();
  if (now) look.value = now;
  look.addEventListener("input", function () {
    document.documentElement.style.setProperty("--b", look.value);
    try { localStorage.setItem("agora-look", look.value); } catch (e) {}
  });
}

// On a narrow screen the tree starts folded.
var box = document.querySelector(".treebox");
if (box && window.matchMedia("(max-width: 860px)").matches) box.removeAttribute("open");

// A row menu closes when you click elsewhere.
document.addEventListener("click", function (e) {
  document.querySelectorAll("details.rm[open]").forEach(function (d) {
    if (!d.contains(e.target)) d.removeAttribute("open");
  });
});

// When the top bar scrolls out of view, its Pause and Stop float at the bottom right.
var floatrun = document.querySelector(".floatrun");
var bar = document.querySelector("header.bar");
function copyRunButtons() {
  var runs = bar && bar.querySelector(".runs");
  if (!floatrun || !runs) return;
  floatrun.innerHTML = Array.prototype.map.call(runs.querySelectorAll("form"), function (f) { return f.outerHTML; }).join("");
  // Icons only: the words move into the button's name and its tooltip.
  floatrun.querySelectorAll("button").forEach(function (b) {
    var words = b.textContent.trim();
    b.setAttribute("aria-label", words);
    b.title = words;
    b.className = "fb" + (b.classList.contains("stop") ? " stop" : "");
    var icon = b.querySelector("svg");
    if (icon) b.innerHTML = icon.outerHTML;
  });
}
if (floatrun && bar && "IntersectionObserver" in window) {
  copyRunButtons();
  new IntersectionObserver(function (seen) {
    floatrun.hidden = seen[0].isIntersecting;
  }).observe(bar);
}

// Pause, Stop and Resume reload the page; keep the place you were reading.
document.addEventListener("submit", function (e) {
  if (e.target.action && e.target.action.indexOf("/run/") !== -1) {
    try { sessionStorage.setItem("agora-scroll", String(window.scrollY)); } catch (err) {}
  }
});
try {
  var y = sessionStorage.getItem("agora-scroll");
  if (y !== null) { sessionStorage.removeItem("agora-scroll"); window.scrollTo(0, Number(y)); }
} catch (err) {}

// New project: what the spend limit comes to in the other unit, at the chosen model's prices.
function otherUnit() {
  var note = document.getElementById("other-unit"), price = document.getElementById("model-price");
  var amount = document.getElementById("limit_amount"), unit = document.querySelector("select[name=limit_unit]");
  if (!note || !amount || !unit) return;
  if (!price || !Number(price.dataset.in)) { note.textContent = ""; return; }
  var n = Number(amount.value), pin = Number(price.dataset.in), pout = Number(price.dataset.out);
  if (!n) { note.textContent = ""; return; }
  var name = price.dataset.name;
  if (unit.value === "money") {
    note.textContent = "At " + name + "'s prices, $" + n + " is about " + millions(n / pin) + " tokens in, or " + millions(n / pout) + " tokens out.";
  } else {
    note.textContent = "At " + name + "'s prices, " + n.toLocaleString() + " tokens cost between $" +
      (n * pin / 1e6).toFixed(2) + " (all in) and $" + (n * pout / 1e6).toFixed(2) + " (all out).";
  }
}
function millions(m) { return m >= 1 ? m.toFixed(1) + " million" : Math.round(m * 1000).toLocaleString() + " thousand"; }
document.addEventListener("input", function (e) { if (e.target.closest("form")) otherUnit(); });
document.addEventListener("change", function (e) { if (e.target.closest("form")) otherUnit(); });
document.body.addEventListener("htmx:afterSwap", otherUnit);
otherUnit();

// Small windows: a button with data-open shows its dialog. Cancel closes it and changes nothing.
// Heard on the way down, so a menu that stops clicks from opening its row does not stop this.
document.addEventListener("click", function (e) {
  var opener = e.target.closest("[data-open]");
  if (!opener) return;
  var win = document.getElementById(opener.dataset.open);
  if (win && win.showModal) { e.preventDefault(); document.body.appendChild(win); win.showModal(); }
}, true);

// A long title is set smaller; a folded text opens when clicked.
function calmTitles() {
  document.querySelectorAll("main h1").forEach(function (h) { h.classList.toggle("long", h.textContent.trim().length > 32); });
}
calmTitles();
document.addEventListener("click", function (e) {
  var fold = e.target.closest(".fold");
  if (fold) fold.classList.toggle("open");
});

// New project: Start waits until the list of models has arrived.
function modelsReady() {
  var start = document.getElementById("start-project");
  if (!start) return;
  var ready = !!document.querySelector("select[name=model] option");
  start.disabled = !ready;
  document.getElementById("start-wait").hidden = ready;
}
modelsReady();
document.addEventListener("htmx:afterSwap", modelsReady);

// A form that asks a model says so while it waits.
document.addEventListener("submit", function (e) {
  var wait = e.target.dataset && e.target.dataset.wait, b = wait && e.target.querySelector("button");
  if (b) { b.dataset.was = b.textContent; b.textContent = wait; setTimeout(function () { b.disabled = true; }, 0); }
});

// The council's message box: the To label names the members ticked.
// A long card: its coloured underlay is tilted, and a tilt that suits a small card
// drifts far out on a tall one. So the tilt shrinks with the height, and a very
// tall card is drawn without the torn-edge filter, which some screens cannot
// draw over so large an area.
function settle() {
  document.querySelectorAll(".slab").forEach(function (card) {
    var h = card.offsetHeight;
    card.style.setProperty("--rot", h > 500 ? (0.6 * 500 / h).toFixed(3) + "deg" : "0.6deg");
    card.classList.toggle("tall", h > 1600);
  });
}
window.addEventListener("load", settle);
window.addEventListener("resize", settle);

function toLabels() {
  settle();
  document.querySelectorAll(".topick").forEach(function (box) {
    var names = Array.prototype.map.call(box.querySelectorAll("input:checked"), function (i) { return i.dataset.name; });
    var label = box.querySelector("summary b");
    label.textContent = names.length ? names.join(", ") : label.dataset.all;
  });
}
document.addEventListener("change", function (e) { if (e.target.closest && e.target.closest(".topick")) toLabels(); });

// After an answer, the same member's next question opens by itself.
(function () {
  var win = /^#ask-\d+$/.test(location.hash) && document.querySelector("dialog" + location.hash);
  if (win && win.showModal) { document.body.appendChild(win); win.showModal(); history.replaceState(null, "", location.pathname + location.search); }
})();

// How they will discuss: Save shows once something in the rounds was changed.
function dirtyWay(e) {
  var form = e.target.form || (e.target.closest && e.target.closest("form"));
  if (form && form.id === "wayform") form.classList.add("dirty");
}
document.addEventListener("input", dirtyWay);
document.addEventListener("change", dirtyWay);

// The canvas: drag a member by its handle, or use the arrow keys on the handle,
// to change the selected conversation's speaking order. The new order is saved at once.
(function () {
  var row = null, body = null, start = "";
  function rows(b) { return Array.prototype.slice.call(b.querySelectorAll("tr[data-id]")); }
  function order(b) { return rows(b).map(function (r) { return r.dataset.id; }).join(","); }
  function renumber(b) {
    var n = 0;
    rows(b).forEach(function (r) { var o = r.querySelector(".ord"); if (o && r.dataset.id !== "M") o.textContent = ++n; });
  }
  function save(b) {
    renumber(b);
    var data = new URLSearchParams({conversation_id: b.dataset.conv, order: order(b)});
    fetch(b.dataset.reorder, {method: "POST", body: data});
  }
  document.addEventListener("pointerdown", function (e) {
    var grab = e.target.closest && e.target.closest(".grab");
    if (!grab) return;
    row = grab.closest("tr"); body = row.parentNode; start = order(body);
    row.classList.add("dragging"); body.parentNode.classList.add("sorting");
    grab.setPointerCapture(e.pointerId); e.preventDefault();
  });
  document.addEventListener("pointermove", function (e) {
    if (!row) return;
    rows(body).some(function (other) {
      if (other === row) return false;
      var box = other.getBoundingClientRect(), mid = box.top + box.height / 2;
      if (e.clientY > box.top && e.clientY < box.bottom) {
        body.insertBefore(row, e.clientY < mid ? other : other.nextSibling);
        return true;
      }
      return false;
    });
  });
  function drop() {
    if (!row) return;
    row.classList.remove("dragging"); body.parentNode.classList.remove("sorting");
    if (order(body) !== start) save(body);
    row = null;
  }
  document.addEventListener("pointerup", drop);
  document.addEventListener("pointercancel", drop);
  document.addEventListener("keydown", function (e) {
    var grab = e.target.closest && e.target.closest(".grab");
    if (!grab || (e.key !== "ArrowUp" && e.key !== "ArrowDown")) return;
    var r = grab.closest("tr"), b = r.parentNode, all = rows(b), at = all.indexOf(r), to = at + (e.key === "ArrowUp" ? -1 : 1);
    e.preventDefault();
    if (to < 0 || to >= all.length) return;
    b.insertBefore(r, e.key === "ArrowUp" ? all[to] : all[to].nextSibling);
    save(b); grab.focus();
  });
})();

// Clicks answered in place. A form, or a link that stays on this page, no
// longer loads the whole page: Agora fetches the result and changes only what
// is different, so you stay where you were reading. Anything that leads to
// another page still goes there.
(function () {
  var PARTS = ["main#main", "header.bar", "nav.tree"];
  function samePage(url) { return url.origin === location.origin && url.pathname === location.pathname; }
  var shown = location.pathname + location.search;                    // the page on screen, without its #place
  function tell(message) {
    var win = document.createElement("dialog");
    win.className = "slab win";
    win.innerHTML = "<h3>Problem</h3><p></p><p class='note'>Nothing else was changed.</p>" +
      "<form method='dialog'><p class='acts'><button class='btn pri'>Close</button></p></form>";
    win.querySelector("p").textContent = message;
    document.body.appendChild(win);
    win.addEventListener("close", function () { win.remove(); });
    win.showModal();
  }
  function show(html, url, push, sent) {
    var fresh = new DOMParser().parseFromString(html, "text/html");
    document.querySelectorAll("body > dialog").forEach(function (d) { if (d.open) d.close(); d.remove(); });
    PARTS.forEach(function (sel) {
      var a = document.querySelector(sel), b = fresh.querySelector(sel);
      if (a && b) {
        morph(a, b, true);
        Array.prototype.forEach.call(b.attributes, function (at) { a.setAttribute(at.name, at.value); });
        a.querySelectorAll("form").forEach(function (f) {
          var box = f !== sent && f.hasAttribute("data-draft") && f.querySelector("textarea"), typed = box && box.value;
          f.reset();                                                          // fields show what Agora now holds,
          if (typed && !box.value) box.value = typed;                         // but words not sent yet stay in their box
        });
      }
    });
    document.title = fresh.title || document.title;
    if (window.htmx) htmx.process(document.body);
    if (typeof copyRunButtons === "function") copyRunButtons();
    if (typeof calmTitles === "function") calmTitles();
    if (typeof toLabels === "function") toLabels();
    runAfter(document);
    history[push ? "pushState" : "replaceState"](null, "", url.pathname + url.search);
    shown = url.pathname + url.search;
    var target = url.hash && document.querySelector(url.hash);
    if (target && target.nodeName === "DIALOG") { document.body.appendChild(target); target.showModal(); }
    else if (target) { target.scrollIntoView({block: "nearest"}); }
  }
  function load(url, push, sent) {
    return fetch(url.pathname + url.search, {headers: {"X-Agora-In-Place": "1"}}).then(function (r) {
      return r.text().then(function (html) { if (r.ok) show(html, url, push, sent); else location.href = url.href; });
    });
  }
  function failed(html) {
    var page = new DOMParser().parseFromString(html, "text/html"), said = page.querySelector("main b");
    tell(said ? said.textContent : (page.body.textContent || "Something went wrong.").trim().slice(0, 400));
  }
  document.addEventListener("submit", function (e) {
    var form = e.target, by = e.submitter;
    if (e.defaultPrevented || !window.fetch || !window.DOMParser) return;
    if ((by && by.getAttribute("formmethod") === "dialog") || form.getAttribute("method") === "dialog") return;
    if (form.target === "_blank" || form.hasAttribute("data-full") || form.closest("[hx-post],[hx-get]") || form.hasAttribute("hx-post")) return;
    if ((form.method || "get").toLowerCase() !== "post") return;
    e.preventDefault();
    var action = (by && by.getAttribute("formaction")) || form.getAttribute("action") || location.href;
    var data = new FormData(form, by && by.name ? by : undefined);
    if (by && by.name && !data.has(by.name)) data.append(by.name, by.value);      // a browser that leaves the pressed button out
    var body = form.enctype === "multipart/form-data" ? data : new URLSearchParams(data);
    fetch(action, {method: "POST", body: body, headers: {"X-Agora-In-Place": "1"}}).then(function (r) {
      var kind = r.headers.get("content-type") || "";
      if (r.ok && kind.indexOf("json") !== -1) {
        return r.json().then(function (where) {
          var url = new URL(where.go, location.href);
          if (samePage(url)) return load(url, false, form);
          location.href = url.href;
        });
      }
      return r.text().then(function (html) {
        if (!r.ok) {
          failed(html);
          form.querySelectorAll("button[data-was]").forEach(function (b) { b.disabled = false; b.textContent = b.dataset.was; b.removeAttribute("data-was"); });
        } else { document.open(); document.write(html); document.close(); }
      });
    }).catch(function () { form.setAttribute("data-full", ""); form.submit(); });
  });
  document.addEventListener("click", function (e) {
    var link = e.target.closest && e.target.closest("a[href]");
    if (!link || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || link.target || link.hasAttribute("download")) return;
    var url = new URL(link.href, location.href);
    if (!samePage(url) || (url.search === location.search && url.hash)) return;     // a jump within the page stays a jump
    e.preventDefault();
    load(url, true);
  });
  window.addEventListener("popstate", function () {
    if (location.pathname + location.search === shown) return;          // a jump within the page, or back from one
    load(new URL(location.href), false);
  });
})();
