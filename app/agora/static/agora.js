// Live updates. A part of a page that names an events address listens on it,
// and fetches its changed piece when the program says something changed.
document.querySelectorAll("[data-events]").forEach(function (part) {
  var line = new EventSource(part.dataset.events);
  line.onmessage = function () {
    htmx.ajax("GET", part.dataset.refresh, { target: part, swap: "innerHTML" });
  };
});
