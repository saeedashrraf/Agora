/* Replay: the slider shows the council as it stood after a round; Play steps through the rounds. */
(function () {
  function setUp(root) {
    var box = root.querySelector && root.querySelector("[data-replay]");
    if (!box || box.dataset.ready) return;
    box.dataset.ready = "1";
    var pick = box.querySelector("[data-round-pick]"), said = box.querySelector("[data-round-said]"),
        play = box.querySelector("[data-play]"), timer = null, last = +pick.max;
    function show(r) {
      box.querySelectorAll("td[data-round], th[data-round], .rchanges li[data-round]").forEach(function (el) {
        el.classList.toggle("later", +el.dataset.round > r);
      });
      box.querySelectorAll("[data-tally]").forEach(function (el) { el.hidden = +el.dataset.tally !== r; });
      box.querySelectorAll("[data-said]").forEach(function (el) { el.hidden = +el.dataset.said !== r; });
      said.textContent = "Round " + r + " of " + last;
    }
    function stop() {
      clearInterval(timer); timer = null;
      play.setAttribute("aria-pressed", "false"); play.querySelector("span").textContent = "Play";
    }
    pick.addEventListener("input", function () { stop(); show(+pick.value); });
    play.addEventListener("click", function () {
      if (timer) return stop();
      if (+pick.value >= last) pick.value = pick.min;
      show(+pick.value);
      play.setAttribute("aria-pressed", "true"); play.querySelector("span").textContent = "Pause";
      timer = setInterval(function () {
        if (+pick.value >= last) return stop();
        pick.value = +pick.value + 1; show(+pick.value);
      }, 1600);
    });
  }
  (window.agoraAfter = window.agoraAfter || []).push(setUp);
})();
