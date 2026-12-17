"use strict";
(function () {
  try {
    var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var skipParam = /(?:^|[?&])nointro=1(?:&|$)/.test(location.search || "");
    var introDisabled = localStorage.getItem("hg_gate_intro") === "0";
    var seen = sessionStorage.getItem("hg_threshold_opened") === "1";
    if (!reduced && !skipParam && !introDisabled && !seen) {
      document.documentElement.classList.add("hg-gate-boot");
    }
  } catch (e) {
    /* Ignore storage access errors in restricted modes */
  }
})();
