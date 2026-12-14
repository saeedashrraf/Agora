// The Assistant: a coin in the bottom corner opens its box; the box is loaded from Agora and remembers being open.
(function () {
  var coin = document.querySelector("[data-assistant-open]"), box = document.getElementById("assistant-box");
  if (!coin || !box) return;
  function here() { return location.pathname + location.search; }
  function fill() {
    var p = box.querySelector("[data-assistant-page]"); if (p) p.value = here();
    var chat = box.querySelector("#as-chat"); if (chat) chat.scrollTop = chat.scrollHeight;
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
