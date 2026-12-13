// Diagrams in chat: a mermaid block is drawn in place, with its source a click away.
// Agora's own copy of the drawing library is loaded only on a page that has a diagram.
(function () {
  var loading = null, n = 0;
  function load() {
    if (!loading) loading = new Promise(function (ok, no) {
      if (window.mermaid) return ok(window.mermaid);
      var s = document.createElement("script");
      s.src = "/static/vendor/mermaid.min.js";
      s.onload = function () { ok(window.mermaid); };
      s.onerror = no;
      document.head.appendChild(s);
    }).then(function (m) {
      m.initialize({startOnLoad: false, securityLevel: "strict", theme: "base", fontFamily: "inherit",
        flowchart: {htmlLabels: false, useMaxWidth: true},
        themeVariables: {primaryColor: "#FFFAF0", primaryBorderColor: "#21140E", primaryTextColor: "#21140E",
                         lineColor: "#21140E", secondaryColor: "#F1E6D0", tertiaryColor: "#F7F1E7", fontSize: "14px"}});
      return m;
    });
    return loading;
  }
  // A button of the diagram's toolbar; with a mark, the mark is shown and the name is its label and tip.
  function button(label, act, mark) {
    var b = document.createElement("button");
    b.type = "button"; b.className = "dia-btn" + (mark ? " dia-ic" : ""); b.textContent = mark || label;
    if (mark) { b.setAttribute("aria-label", label); b.title = label; }
    b.addEventListener("click", act);
    return b;
  }
  function group(bar) {                                  // the zoom buttons sit together at the end of the toolbar
    var g = document.createElement("span");
    g.className = "dia-tools";
    bar.appendChild(g);
    return g;
  }
  // Zoom with the buttons, or with Ctrl and the wheel; move by dragging. Reset puts it back.
  function zoomable(box, bar) {
    var svg = box.querySelector("svg");
    if (!svg) return;
    var s = 1, x = 0, y = 0, from = null;
    svg.style.transformOrigin = "0 0";
    function apply() { svg.style.transform = "translate(" + x + "px," + y + "px) scale(" + s + ")"; }
    function zoom(f, px, py) {
      var ns = Math.min(8, Math.max(0.25, s * f));
      if (px === undefined) { px = box.clientWidth / 2; py = box.clientHeight / 2; }
      x = px - (px - x) * ns / s; y = py - (py - y) * ns / s; s = ns; apply();
    }
    box.classList.add("zoomable");
    box.addEventListener("wheel", function (e) {
      if (!e.ctrlKey && !e.metaKey) return;               // without Ctrl the page scrolls as usual
      e.preventDefault();
      var r = box.getBoundingClientRect();
      zoom(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.clientX - r.left, e.clientY - r.top);
    }, {passive: false});
    box.addEventListener("pointerdown", function (e) {
      from = {px: e.clientX, py: e.clientY, x: x, y: y};
      box.setPointerCapture(e.pointerId); box.classList.add("moving");
    });
    box.addEventListener("pointermove", function (e) {
      if (!from) return;
      x = from.x + e.clientX - from.px; y = from.y + e.clientY - from.py; apply();
    });
    function stop() { from = null; box.classList.remove("moving"); }
    box.addEventListener("pointerup", stop);
    box.addEventListener("pointercancel", stop);
    group(bar).append(button("Zoom out", function () { zoom(1 / 1.25); }, "\u2212"),
                      button("Zoom in", function () { zoom(1.25); }, "+"),
                      button("Reset", function () { s = 1; x = 0; y = 0; apply(); }, "1:1"));
  }
  function larger(svg) {
    var win = document.createElement("dialog");
    win.className = "slab win dia-big";
    win.innerHTML = "<div class='dia-draw'>" + svg + "</div><p class='acts dia-bar'></p>" +
                    "<form method='dialog'><p class='acts'><button class='btn'>Close</button></p></form>";
    win.addEventListener("close", function () { win.remove(); });
    document.body.appendChild(win);
    win.showModal();
    zoomable(win.querySelector(".dia-draw"), win.querySelector(".dia-bar"));
  }
  function draw(root) {
    var found = root.querySelectorAll('pre.code[data-lang="mermaid"]:not([data-drawn]), pre.mermaid:not([data-drawn])');
    if (!found.length) return;
    load().then(function (m) {
      found.forEach(function (pre) {
        if (pre.dataset.drawn) return;
        pre.dataset.drawn = "1";
        var src = pre.textContent, inChat = pre.classList.contains("code");
        var box = document.createElement("div");
        box.className = "dia-draw";
        var fig = pre.closest("figure");
        if (inChat) {                                   // a message: the drawing, then a line to see its source or open it larger
          fig = document.createElement("figure");
          fig.className = "dia";
          pre.parentNode.insertBefore(fig, pre);
          var cap = document.createElement("figcaption");
          cap.appendChild(document.createElement("b")).textContent = "Diagram";
          var shows = cap.appendChild(button("Source", function () {
            var on = fig.classList.toggle("showsrc");
            shows.classList.toggle("on", on); shows.setAttribute("aria-pressed", on);
          }));
          fig.append(box, cap, pre);
        } else {
          pre.parentNode.insertBefore(box, pre);
        }
        m.render("dia" + (++n) + "-" + Date.now(), src).then(function (out) {
          box.innerHTML = out.svg;
          box.setAttribute("role", "img");
          box.setAttribute("aria-label", "Diagram");
          if (inChat) {
            var cap = fig.querySelector("figcaption");
            zoomable(box, cap);
            cap.querySelector(".dia-tools").appendChild(button("Larger", function () { larger(out.svg); }, "\u2922"));
          } else {
            pre.hidden = true;
            var bar = document.createElement("p");
            bar.className = "acts dia-bar";
            box.after(bar);
            zoomable(box, bar);
          }
        }).catch(function () {
          (fig || box).classList.add("failed");
          box.textContent = "Could not draw this diagram; its source is below.";
        });
      });
    }).catch(function () { /* the library could not load: the source stays as it is */ });
  }
  window.agoraAfter = window.agoraAfter || [];
  window.agoraAfter.push(draw);
})();
