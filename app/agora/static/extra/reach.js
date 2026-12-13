/* In reach: the floating Pause and Stop buttons sit above a message box that stays at the bottom of the screen. */
(function () {
  function place() {
    var box = document.querySelector("#compose, #say"), stuck = box && getComputedStyle(box).position === "sticky";
    document.documentElement.style.setProperty("--reach", stuck ? box.offsetHeight + 12 + "px" : "0px");
  }
  (window.agoraAfter = window.agoraAfter || []).push(place);
  window.addEventListener("resize", place);
})();
