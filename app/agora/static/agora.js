// A few lines of JavaScript; everything else is plain pages.

// Live parts. A part names an events address and the address of its own
// fresh copy. One line is opened per events address; when the program says
// something changed, every part on that line fetches its fresh copy.
var lines = {};
document.querySelectorAll("[data-events]").forEach(function (part) {
  var url = part.dataset.events;
  if (!lines[url]) {
    lines[url] = [];
    var line = new EventSource(url);
    line.onmessage = function () {
      lines[url].forEach(function (p) {
        if (p.querySelector("details.rm[open]")) return;  // a menu is open: leave it be
        htmx.ajax("GET", p.dataset.refresh, { target: p, swap: "innerHTML" });
      });
    };
  }
  lines[url].push(part);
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
