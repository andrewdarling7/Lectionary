(function () {
  var slider = document.getElementById('fontSizeSlider');
  if (!slider) return;

  var storageKey = 'lectionaryBaseFontSizePx';
  var min = parseInt(slider.min || '14', 10);
  var max = parseInt(slider.max || '80', 10);
  var defaultSize = parseInt(slider.value || '16', 10);
  var size = defaultSize;

  try {
    var saved = parseInt(localStorage.getItem(storageKey), 10);
    if (!Number.isNaN(saved)) size = saved;
  } catch (error) {
    // The control still works if browser storage is unavailable.
  }

  size = Math.min(Math.max(size, min), max);
  applyFontSize(size);
  slider.value = String(size);

  slider.addEventListener('input', function () {
    var nextSize = parseInt(slider.value, 10);
    if (Number.isNaN(nextSize)) return;
    nextSize = Math.min(Math.max(nextSize, min), max);
    applyFontSize(nextSize);
    try {
      localStorage.setItem(storageKey, String(nextSize));
    } catch (error) {
      // Keep the current page usable if browser storage is unavailable.
    }
  });

  function applyFontSize(px) {
    document.documentElement.style.setProperty('--base-font-size', px + 'px');
  }

})();

(function () {
  var topButton = document.getElementById('backToTopBtn');
  if (!topButton) return;

  topButton.addEventListener('click', function () {
    var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
  });
})();
