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

  /* contact form: POST to the backend when configured, otherwise open the email app */
  var form = $('#contact-form'), status = $('#contact-status');
  var MSG = {
    en: { sending: 'Sending…', ok: 'Thank you, your message reached me.', fail: 'Could not send it from here. ', mail: 'Email me directly' },
    ar: { sending: 'جاري الإرسال…', ok: 'شكرًا، وصلتني رسالتك.', fail: 'تعذّر الإرسال من هنا. ', mail: 'راسلني مباشرة' }
  };
  function mailto(d) {
    var body = d.get('message') + '\n\n\u2014 ' + d.get('name') + ' (' + d.get('email') + ')';
    return 'mailto:' + form.dataset.to + '?subject=' + encodeURIComponent(d.get('subject')) + '&body=' + encodeURIComponent(body);
  }
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var d = new FormData(form), api = (window.OMAR_CONFIG || {}).chatApi, m = MSG[document.documentElement.lang === 'ar' ? 'ar' : 'en'];
    if (!api) { location.href = mailto(d); return; }
    var btn = form.querySelector('button[type=submit]'); btn.disabled = true;
    status.className = 'note'; status.textContent = m.sending;
    fetch(api.replace(/\/$/, '') + '/contact', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: d.get('name'), email: d.get('email'), subject: d.get('subject'), message: d.get('message'), website: d.get('website') || '' })
    }).then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (x) {
        if (!x.ok) throw new Error(x.j.detail || 'error');
        status.className = 'note ok'; status.textContent = m.ok; form.reset(); window.track && window.track('contact-form-sent');
      })
      .catch(function (err) {
        status.className = 'note err'; status.textContent = m.fail;
        var a = document.createElement('a'); a.href = mailto(d); a.textContent = m.mail; status.appendChild(a);
      })
      .finally(function () { btn.disabled = false; });
  });

  /* gentle reveal */
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { threshold: 0.08 });
    document.querySelectorAll('.card, .timeline li, .skills > div, .qa').forEach(function (el) { el.classList.add('rv'); io.observe(el); });
  }
})();
