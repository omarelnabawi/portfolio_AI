/* Privacy-friendly analytics (Umami Cloud): no cookies, no personal data, respects Do Not Track.
   Only loads when config.js has umamiId. track() sends event names and small labels, never chat or form text. */
(function () {
  var id = (window.OMAR_CONFIG || {}).umamiId;
  window.track = function (name, data) {
    try { if (window.umami && window.umami.track) window.umami.track(name, data); } catch (e) { /* ignore */ }
  };
  if (!id) return;
  var s = document.createElement('script');
  s.defer = true; s.src = 'https://cloud.umami.is/script.js';
  s.setAttribute('data-website-id', id); s.setAttribute('data-do-not-track', 'true');
  document.head.appendChild(s);
  /* clicks on elements marked data-track="name" or data-track="name:type" */
  document.addEventListener('click', function (e) {
    var el = e.target.closest ? e.target.closest('[data-track]') : null;
    if (!el) return;
    var p = el.getAttribute('data-track').split(':');
    window.track(p[0], p[1] ? { type: p[1] } : undefined);
  });
})();
