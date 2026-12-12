/* Expression system. Reads assets/avatar/manifest.json; if it is missing, the page keeps the single portrait.
   manifest: {"frames":{"neutral":"assets/avatar/neutral.webp","blink":"...","talk_open":"...","talk_half":"...",
              "smile":"...","laugh":"...","thinking":"...","listening":"...","apologetic":"...","serious":"...",
              "confident":"...","surprised":"...","wave":"..."}}
   Only "neutral" is required; any other missing frame falls back to neutral. */
(function () {
  var targets = [document.getElementById('portrait-img'), document.getElementById('chat-face-img')].filter(Boolean);
  var frames = null, current = 'neutral', talkTimer = null, blinkTimer = null, holdTimer = null, mouthOpen = false;
  var cache = {};

  function url(name) { return frames && (frames[name] || frames.neutral); }

  function show(name) {
    if (!frames) return;
    var src = url(name); if (!src || src === cache.cur) return;
    cache.cur = src;
    targets.forEach(function (img) {
      var layer = new Image(); layer.className = 'expr-layer'; layer.alt = '';
      layer.onload = function () {
        img.parentNode.appendChild(layer);
        requestAnimationFrame(function () { layer.classList.add('show'); });
        setTimeout(function () { img.src = src; layer.remove(); }, 320);
      };
      layer.src = src;
    });
  }

  function scheduleBlink() {
    clearTimeout(blinkTimer);
    blinkTimer = setTimeout(function () {
      if (current === 'neutral' && frames && frames.blink) { show('blink'); setTimeout(function () { show(current); }, 130); }
      scheduleBlink();
    }, 3000 + Math.random() * 3500);
  }

  var api = {
    set: function (name) {
      current = frames && frames[name] ? name : 'neutral';
      show(current);
    },
    /* state: idle | listening | thinking | talking */
    state: function (s) {
      clearInterval(talkTimer); clearTimeout(holdTimer);
      if (s === 'talking') {
        talkTimer = setInterval(function () {
          mouthOpen = !mouthOpen;
          show(mouthOpen ? (frames.talk_open ? 'talk_open' : 'neutral') : (frames.talk_half ? 'talk_half' : 'neutral'));
        }, 150);
      } else {
        api.set(s === 'thinking' ? 'thinking' : s === 'listening' ? 'listening' : 'neutral');
      }
    },
    /* show an emotion for a moment, then go back to neutral */
    emote: function (name, ms) {
      clearInterval(talkTimer); api.set(name);
      holdTimer = setTimeout(function () { api.set('neutral'); }, ms || 3200);
    },
    ready: false
  };
  window.omarExpr = api;

  fetch('assets/avatar/manifest.json').then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (m) {
    if (!m || !m.frames || !m.frames.neutral) return;
    frames = m.frames; api.ready = true;
    Object.keys(frames).forEach(function (k) { var i = new Image(); i.src = frames[k]; });
    scheduleBlink();
  }).catch(function () { /* no manifest yet: single portrait */ });
})();
