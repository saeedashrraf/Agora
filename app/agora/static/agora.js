// A few lines of JavaScript; everything else is plain pages.

// Live parts. A part names an events address and the address of its own
// fresh copy. One line is opened per events address; when the program says
// something changed, every part on that line fetches its fresh copy.
// Changes arriving close together are fetched once, and a tab you are not
// looking at holds no line open: Chrome allows only six per site, so idle tabs
// must not make the next page wait. It catches up when you come back to it.
var lines = {};
function refresh(url) {
  lines[url].parts.forEach(function (p) {
    if (p.querySelector("details.rm[open]")) return;  // a menu is open: leave it be
    fetch(p.dataset.refresh).then(function (r) { return r.ok ? r.text() : null; }).then(function (html) {
      if (html === null) return;
      p.innerHTML = html;
      htmx.process(p);  // buttons in the fresh copy that post with HTMX
      if (p.matches("header.bar")) copyRunButtons();
      if (typeof calmTitles === "function") calmTitles();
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

// Picking another way of discussing shows that way's meaning at once, unless you wrote your own.
document.addEventListener("change", function (e) {
  if (e.target.id !== "cw") return;
  var box = document.getElementById("cwd"), means = JSON.parse(e.target.dataset.means);
  var usual = Object.keys(means).some(function (k) { return means[k] === box.value.trim(); });
  if (usual || box.value.trim() === e.target.dataset.was.trim()) box.value = means[e.target.value] || "";
});
// A form that asks a model says so while it waits.
document.addEventListener("submit", function (e) {
  var wait = e.target.dataset && e.target.dataset.wait, b = wait && e.target.querySelector("button");
  if (b) { b.textContent = wait; setTimeout(function () { b.disabled = true; }, 0); }
});
