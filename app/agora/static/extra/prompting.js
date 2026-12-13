// Prompt rules: a box for instructions counts its words against the part's budget as the person types.
window.agoraAfter = window.agoraAfter || [];
window.agoraAfter.push(function (root) {
  root.querySelectorAll("textarea[data-budget]").forEach(function (box) {
    if (box.dataset.counted) return;
    box.dataset.counted = "1";
    var out = document.createElement("p");
    out.className = "note wcount";
    out.setAttribute("aria-live", "polite");
    box.insertAdjacentElement("afterend", out);
    var show = function () {
      var n = (box.value.match(/\S+/g) || []).length, max = +box.dataset.budget;
      out.textContent = n + " / " + max + " words" + (n > max ? ". Long instructions are followed less well." : "");
      out.classList.toggle("over", n > max);
    };
    box.addEventListener("input", show);
    show();
  });
});
