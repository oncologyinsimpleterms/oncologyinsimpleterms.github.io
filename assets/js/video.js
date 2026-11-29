/* Click-to-load player: the YouTube iframe loads only after a click, so the page stays fast. */
(function () {
  'use strict';
  document.querySelectorAll('.facade').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      var f = document.createElement('iframe');
      f.src = a.getAttribute('data-embed') + '?autoplay=1&rel=0&modestbranding=1';
      f.title = a.getAttribute('data-title');
      f.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';
      f.setAttribute('allowfullscreen', '');
      f.setAttribute('loading', 'lazy');
      f.referrerPolicy = 'strict-origin-when-cross-origin';
      a.replaceWith(f);
      f.focus();
    });
  });
})();
