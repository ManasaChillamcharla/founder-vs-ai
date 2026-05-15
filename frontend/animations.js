/**
 * Founder vs AI — UI animations and interactive effects
 */

(function () {
  "use strict";

  /** Animate progress / meter bars on load */
  function animateMeters() {
    document.querySelectorAll(".fva-meter-fill").forEach(function (el) {
      var target = el.getAttribute("data-target") || el.style.width || "0%";
      el.style.width = "0%";
      requestAnimationFrame(function () {
        setTimeout(function () {
          el.style.width = target;
        }, 100);
      });
    });
  }

  /** Stagger score card entrance */
  function animateScoreCards() {
    var cards = document.querySelectorAll(".fva-score-card");
    cards.forEach(function (card, i) {
      card.style.opacity = "0";
      card.style.transform = "translateY(20px)";
      setTimeout(function () {
        card.style.transition = "opacity 0.5s ease, transform 0.5s ease";
        card.style.opacity = "1";
        card.style.transform = "translateY(0)";
      }, 80 * i);
    });
  }

  /** Scroll chat to bottom */
  function scrollChatToBottom() {
    var container = document.querySelector(".fva-chat-container");
    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }

  /** Pulse verdict badge once */
  function pulseVerdict() {
    var verdict = document.querySelector(".fva-verdict");
    if (verdict) {
      verdict.style.animation = "none";
      verdict.offsetHeight;
      verdict.style.animation = "pulse-glow 2s ease-in-out infinite";
    }
  }

  /** Observe DOM for Streamlit rerenders */
  function init() {
    animateMeters();
    animateScoreCards();
    scrollChatToBottom();
    pulseVerdict();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  var observer = new MutationObserver(function () {
    animateMeters();
    scrollChatToBottom();
  });

  observer.observe(document.body, { childList: true, subtree: true });
})();
