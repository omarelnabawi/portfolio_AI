(function () {
  var root = document.documentElement;
  function $(s, c) { return (c || document).querySelector(s); }

  /* theme */
  var meta = $('meta[name="theme-color"]');
  function syncMeta() { if (meta) meta.content = root.dataset.theme === 'dark' ? '#1a1b1d' : '#f5f2ec'; }
  syncMeta();
  $('#theme-toggle').addEventListener('click', function () {
    var next = root.dataset.theme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next; localStorage.setItem('theme', next); syncMeta();
  });

  /* language (EN / AR, RTL) */
  function setLang(l) {
    root.lang = l; root.dir = l === 'ar' ? 'rtl' : 'ltr'; localStorage.setItem('lang', l);
    document.querySelectorAll('[data-ph-en]').forEach(function (el) { el.placeholder = el.getAttribute('data-ph-' + l); });
    document.dispatchEvent(new CustomEvent('langchange', { detail: l }));
  }
  $('#lang-toggle').addEventListener('click', function () { setLang(root.lang === 'ar' ? 'en' : 'ar'); });
  setLang(root.lang);

  /* mobile menu */
  var burger = $('#burger'), menu = $('#menu');
  burger.addEventListener('click', function () {
    var open = menu.classList.toggle('open'); burger.setAttribute('aria-expanded', open);
  });
  menu.addEventListener('click', function (e) { if (e.target.tagName === 'A') { menu.classList.remove('open'); burger.setAttribute('aria-expanded', 'false'); } });

  /* contact form -> mailto */
  var form = $('#contact-form');
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var d = new FormData(form);
    var body = d.get('message') + '\n\n— ' + d.get('name') + ' (' + d.get('email') + ')';
    location.href = 'mailto:' + form.dataset.to + '?subject=' + encodeURIComponent(d.get('subject')) + '&body=' + encodeURIComponent(body);
  });

  /* gentle reveal */
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { threshold: 0.08 });
    document.querySelectorAll('.card, .timeline li, .skills > div, .qa').forEach(function (el) { el.classList.add('rv'); io.observe(el); });
  }
})();
