(function () {
  var cfg = window.OMAR_CONFIG || {};
  var $ = function (s) { return document.querySelector(s); };
  var fab = $('#chat-fab'), box = $('#chat'), log = $('#chat-log'), chips = $('#chat-chips'),
      form = $('#chat-form'), input = $('#chat-input'), root = document.documentElement;
  var history = [], busy = false, greeted = false;

  var T = {
    en: {
      hello: "Hi! I'm Omar's AI assistant. I answer from his documents (CV, projects, GitHub), not as the real Omar. Ask about his projects, skills or availability.",
      offline: "Quick-answers mode: the live AI isn't connected yet, so I can answer the common questions below.",
      nomatch: "I don't have a ready answer for that. Try one of the suggestions, or write to Omar at omarelnabawi@gmail.com.",
      err: "The assistant is unavailable right now. Showing a quick answer instead.",
      sources: "Sources: ",
      shareOk: "Sent. Omar will get your conversation and can reply to your email.",
      shareErr: "Could not send it right now. You can email omarelnabawi@gmail.com instead.",
      sending: "Sending…"
    },
    ar: {
      hello: "أهلًا! أنا المساعد الذكي لعمر. أجيب من ملفاته (السيرة الذاتية والمشاريع وGitHub) ولست عمر نفسه. اسألني عن مشاريعه أو مهاراته أو توفّره.",
      offline: "وضع الإجابات السريعة: المساعد الحي غير متصل بعد، فأستطيع الإجابة عن الأسئلة الشائعة أدناه.",
      nomatch: "ليست عندي إجابة جاهزة لهذا. جرّب أحد الاقتراحات، أو راسل عمر على omarelnabawi@gmail.com.",
      err: "المساعد غير متاح الآن. أعرض لك إجابة سريعة بدلًا من ذلك.",
      sources: "المصادر: ",
      shareOk: "تم الإرسال. سيصل عمر المحادثة ويمكنه الرد على بريدك.",
      shareErr: "تعذّر الإرسال الآن. يمكنك مراسلة omarelnabawi@gmail.com مباشرة.",
      sending: "جاري الإرسال…"
    }
  };
  var lang = function () { return root.lang === 'ar' ? 'ar' : 'en'; };
  var t = function (k) { return T[lang()][k]; };

  /* quick answers come from the FAQ in the page, in the current language */
  function faq() {
    return Array.prototype.map.call(document.querySelectorAll('.qa'), function (d) {
      var L = lang();
      return {
        id: d.dataset.q,
        q: d.querySelector('summary span[lang="' + L + '"]').textContent.trim(),
        a: d.querySelector('p span[lang="' + L + '"]').textContent.trim()
      };
    });
  }
  var SUGGEST = ['hr-when', 'hr-where', 'hr-level', 'tech-best', 'tech-rag', 'tech-agents', 'tech-limits'];

  function norm(s) { return s.toLowerCase().replace(/[إأآا]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/[^\p{L}\p{N}\s]/gu, ' '); }
  function bestFaq(text) {
    var words = norm(text).split(/\s+/).filter(function (w) { return w.length > 2; });
    var best = null, bestScore = 0;
    faq().forEach(function (f) {
      var hay = norm(f.q + ' ' + f.a), score = 0;
      words.forEach(function (w) { if (hay.indexOf(w) !== -1) score += norm(f.q).indexOf(w) !== -1 ? 2 : 1; });
      if (score > bestScore) { best = f; bestScore = score; }
    });
    return bestScore >= 2 ? best : null;
  }

  // Minimal safe markdown for answers: escape first, then **bold**, `code` and "- " bullets.
  function md(text) {
    var h = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    h = h.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/`([^`]+)`/g, '<code>$1</code>');
    h = h.replace(/^\s*[-*] /gm, '\u2022 ').replace(/\n/g, '<br>');
    return h;
  }
  function add(cls, text) {
    var el = document.createElement('div'); el.className = 'msg ' + cls; el.textContent = text;
    log.appendChild(el); log.scrollTop = log.scrollHeight; return el;
  }
  function renderChips() {
    chips.textContent = '';
    var all = faq();
    SUGGEST.forEach(function (id) {
      var f = all.filter(function (x) { return x.id === id; })[0]; if (!f) return;
      var b = document.createElement('button'); b.type = 'button'; b.textContent = f.q;
      b.addEventListener('click', function () { ask(f.q, f); });
      chips.appendChild(b);
    });
  }

  function open() {
    window.track && window.track('chat-open');
    box.hidden = false; fab.hidden = true; fab.setAttribute('aria-expanded', 'true');
    if (!greeted) { greeted = true; add('bot', t('hello')); if (!cfg.chatApi) add('sys', t('offline')); renderChips(); }
    setTimeout(function () { input.focus(); }, 50);
    if (window.omarExpr) omarExpr.emote('smile', 2500);
  }
  function close() { box.hidden = true; fab.hidden = false; fab.setAttribute('aria-expanded', 'false'); fab.focus(); }
  fab.addEventListener('click', open);
  $('#chat-close').addEventListener('click', close);
  document.querySelectorAll('[data-open-chat]').forEach(function (b) { b.addEventListener('click', open); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !box.hidden) close(); });
  document.addEventListener('langchange', function () { if (greeted) renderChips(); });
  input.addEventListener('input', function () { if (window.omarExpr && input.value) omarExpr.state('listening'); });

  function offlineAnswer(text, known) {
    var f = known || bestFaq(text);
    add('bot', f ? f.a : t('nomatch'));
    if (window.omarExpr) omarExpr.emote(f ? 'smile' : 'apologetic', 2800);
  }

  async function ask(text, known) {
    if (busy || !text.trim()) return;
    busy = true; add('me', text); input.value = ''; window.track && window.track('chat-question');
    if (!cfg.chatApi) { offlineAnswer(text, known); busy = false; return; }
    if (window.omarExpr) omarExpr.state('thinking');
    var bot = add('bot', '…'), got = '', emotion = 'smile', sources = [];
    try {
      var res = await fetch(cfg.chatApi.replace(/\/$/, '') + '/chat', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, history: history.slice(-6) })
      });
      if (!res.ok) {
        var j = await res.json().catch(function () { return {}; });
        throw new Error(j.detail || ('HTTP ' + res.status));
      }
      var reader = res.body.getReader(), dec = new TextDecoder(), buf = '';
      for (;;) {
        var r = await reader.read(); if (r.done) break;
        buf += dec.decode(r.value, { stream: true });
        var parts = buf.split('\n\n'); buf = parts.pop();
        for (var p of parts) {
          var m = /^event: (\w+)\ndata: (.*)$/s.exec(p); if (!m) continue;
          var data = JSON.parse(m[2]);
          if (m[1] === 'sources') sources = data;
          else if (m[1] === 'token') {
            if (!got && window.omarExpr) omarExpr.state('talking');
            got += data.text; bot.innerHTML = md(got); log.scrollTop = log.scrollHeight;
          } else if (m[1] === 'done') emotion = data.emotion || emotion;
          else if (m[1] === 'error') throw new Error(data.message);
        }
      }
      if (!got) throw new Error('empty');
      if (sources.length) { var s = document.createElement('span'); s.className = 'src'; s.textContent = t('sources') + sources.map(function (x) { return x.title; }).join(' · '); bot.appendChild(s); }
      history.push({ role: 'user', content: text }, { role: 'assistant', content: got });
      if (window.omarExpr) omarExpr.emote(emotion, 3000);
    } catch (e) {
      bot.remove(); add('sys', t('err')); offlineAnswer(text, known);
    } finally { busy = false; }
  }

  form.addEventListener('submit', function (e) { e.preventDefault(); ask(input.value); });

  /* "send this chat to Omar": only on the visitor's explicit action and consent */
  var shareBtn = $('#chat-share'), shareForm = $('#share-form'), shareStatus = $('#share-status');
  function refreshShare() { shareBtn.hidden = !(cfg.chatApi && history.length); }
  var _push = history.push; history.push = function () { var r = _push.apply(history, arguments); refreshShare(); return r; };
  shareBtn.addEventListener('click', function () { shareForm.hidden = !shareForm.hidden; box.classList.toggle('sharing', !shareForm.hidden); shareStatus.textContent = ''; shareStatus.className = 'note'; });
  $('#share-cancel').addEventListener('click', function () { shareForm.hidden = true; box.classList.remove('sharing'); });
  shareForm.addEventListener('submit', async function (e) {
    e.preventDefault();
    var d = new FormData(shareForm), btn = shareForm.querySelector('button[type=submit]');
    btn.disabled = true; shareStatus.className = 'note'; shareStatus.textContent = t('sending');
    try {
      var res = await fetch(cfg.chatApi.replace(/\/$/, '') + '/share-chat', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: d.get('name') || '', email: d.get('email'), consent: !!d.get('consent'), website: d.get('website') || '', history: history.slice(-20) })
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      shareStatus.className = 'note ok'; shareStatus.textContent = t('shareOk'); shareForm.reset(); window.track && window.track('chat-shared');
      setTimeout(function () { shareForm.hidden = true; box.classList.remove('sharing'); }, 2500);
    } catch (err) { shareStatus.className = 'note err'; shareStatus.textContent = t('shareErr'); }
    finally { btn.disabled = false; }
  });
})();
