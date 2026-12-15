// The Assistant: a coin in the bottom corner opens its box; the box is loaded from Agora and remembers being open.
(function () {
  var coin = document.querySelector("[data-assistant-open]"), box = document.getElementById("assistant-box");
  if (!coin || !box) return;
  function here() { return location.pathname + location.search; }
  var kept = null;                       // where the chat was read, and what was open, before Agora refreshed it
  box.addEventListener("htmx:beforeSwap", function () {
    var chat = box.querySelector("#as-chat");
    kept = chat && {top: chat.scrollTop, end: chat.scrollHeight - chat.scrollTop - chat.clientHeight < 40,
                    open: Array.prototype.map.call(chat.querySelectorAll("details"), function (d) { return d.open; })};
  });
  function fill() {
    var p = box.querySelector("[data-assistant-page]"); if (p) p.value = here();
    var chat = box.querySelector("#as-chat"); if (!chat) return;
    if (kept) chat.querySelectorAll("details").forEach(function (d, i) { if (kept.open[i]) d.open = true; });
    chat.scrollTop = !kept || kept.end ? chat.scrollHeight : kept.top;   // it follows the end only if you were there
  }
  function open() {
    box.hidden = false; coin.setAttribute("aria-expanded", "true"); coin.classList.add("on");
    try { sessionStorage.setItem("assistant-open", "1"); } catch (e) {}
    if (window.htmx) htmx.ajax("GET", "/assistant", { target: "#assistant-box", swap: "innerHTML" });
  }
  function close() {
    box.hidden = true; coin.setAttribute("aria-expanded", "false"); coin.classList.remove("on");
    try { sessionStorage.removeItem("assistant-open"); } catch (e) {}
  }
  coin.addEventListener("click", function () { box.hidden ? open() : close(); });
  box.addEventListener("click", function (e) { if (e.target.closest("[data-assistant-close]")) close(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && !box.hidden) close(); });
  box.addEventListener("htmx:afterSwap", fill);
  box.addEventListener("keydown", function (e) {             // Ctrl or Cmd with Enter sends
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && e.target.name === "text") { e.target.form.requestSubmit(); }
  });
  var opened = false; try { opened = sessionStorage.getItem("assistant-open") === "1"; } catch (e) {}
  if (opened) open();
})();
