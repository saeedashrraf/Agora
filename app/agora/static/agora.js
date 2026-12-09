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
        fetch(p.dataset.refresh).then(function (r) { return r.ok ? r.text() : null; }).then(function (html) {
          if (html === null) return;
          p.innerHTML = html;
          htmx.process(p);  // buttons in the fresh copy that post with HTMX
          if (p.matches("header.bar")) copyRunButtons();
        });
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

// When the top bar scrolls out of view, its Pause and Stop float at the bottom right.
var floatrun = document.querySelector(".floatrun");
var bar = document.querySelector("header.bar");
function copyRunButtons() {
  var runs = bar && bar.querySelector(".runs");
  if (!floatrun || !runs) return;
  floatrun.innerHTML = runs.innerHTML;
  // Icons only: the words move into the button's name and its tooltip.
  floatrun.querySelectorAll("button").forEach(function (b) {
    var words = b.textContent.trim();
    b.setAttribute("aria-label", words);
    b.title = words;
    b.className = "fb" + (b.classList.contains("stop") ? " stop" : "");
    b.innerHTML = b.querySelector("svg").outerHTML;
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
