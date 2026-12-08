/**
 * Animated portrait.
 *
 * Draws the photo on a <canvas> and animates it without any video:
 *   - idle     : breathing + head tilt that follows the cursor
 *   - listening: ring pulses
 *   - thinking : ring rotates
 *   - talking  : the jaw region is warped row-by-row according to a 0..1
 *                "level" (mouth opening), plus a tiny head nod.
 *
 * Public API (used later by the chat / voice features):
 *   avatar.setState('idle' | 'listening' | 'thinking' | 'talking')
 *   avatar.setLevel(0..1)            // feed it audio amplitude while talking
 *   avatar.speakFor(ms)              // fake speech envelope (no audio) for demos
 */
(function () {
  // Crop of the source photo (px) and the face landmarks inside it.
  const CROP = { x: 130, y: 150, w: 830, h: 980 };
  const MOUTH = { cx: 538, teethY: 404, rx: 34 };       // mouth centre / teeth line
  const JAW = { start: 405, full: 440, hold: 470, end: 505, maxOpen: 15 };

  const STATUS = {
    idle: 'Online',
    listening: 'Listening…',
    thinking: 'Thinking…',
    talking: 'Speaking…',
  };

  class PortfolioAvatar {
    constructor(root) {
      this.root = root;
      this.canvas = root.querySelector('.avatar-canvas');
      this.stage = root.querySelector('.avatar-stage');
      this.statusEl = root.querySelector('.avatar-status-text');
      this.ctx = this.canvas.getContext('2d');
      this.canvas.width = CROP.w;
      this.canvas.height = CROP.h;
      this.state = 'idle';
      this.level = 0;          // target mouth opening
      this.shown = 0;          // smoothed mouth opening
      this.tilt = { x: 0, y: 0, tx: 0, ty: 0 };
      this.reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

      this.img = new Image();
      this.img.onload = () => { this.ready = true; root.classList.add('is-ready'); this.draw(); };
      this.img.src = root.dataset.src;

      window.addEventListener('pointermove', e => {
        const r = root.getBoundingClientRect();
        const dx = (e.clientX - (r.left + r.width / 2)) / window.innerWidth;
        const dy = (e.clientY - (r.top + r.height / 3)) / window.innerHeight;
        this.tilt.tx = Math.max(-1, Math.min(1, dx * 2));
        this.tilt.ty = Math.max(-1, Math.min(1, dy * 2));
      }, { passive: true });

      this.setState('idle');
      this.last = performance.now();
      if (!this.reduced) requestAnimationFrame(t => this.loop(t));
    }

    setState(s) {
      this.state = s;
      this.root.dataset.state = s;
      if (this.statusEl) this.statusEl.textContent = STATUS[s] || '';
      if (s !== 'talking') this.level = 0;
    }

    setLevel(v) { this.level = Math.max(0, Math.min(1, v)); }

    /** Fake speech envelope, handy for demos and tests. */
    speakFor(ms) {
      this.setState('talking');
      const t0 = performance.now();
      const tick = now => {
        const t = now - t0;
        if (t > ms) { this.setState('idle'); return; }
        const syl = Math.abs(Math.sin(t / 95)) * (0.55 + 0.45 * Math.abs(Math.sin(t / 430)));
        this.setLevel(syl);
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    }

    loop(now) {
      const dt = Math.min(0.05, (now - this.last) / 1000);
      this.last = now;

      // ease mouth + tilt
      const k = 1 - Math.pow(0.0005, dt);
      this.shown += (this.level - this.shown) * Math.min(1, k * 1.6);
      this.tilt.x += (this.tilt.tx - this.tilt.x) * k * 0.6;
      this.tilt.y += (this.tilt.ty - this.tilt.y) * k * 0.6;

      const breathe = Math.sin(now / 1500) * 0.5 + 0.5;
      const nod = this.shown * 3;
      this.stage.style.transform =
        `perspective(900px) rotateY(${this.tilt.x * 7}deg) rotateX(${-this.tilt.y * 4}deg) ` +
        `translateY(${nod}px) scale(${1 + breathe * 0.008})`;
      this.root.style.setProperty('--level', this.shown.toFixed(3));

      this.draw();
      requestAnimationFrame(t => this.loop(t));
    }

    draw() {
      if (!this.ready) return;
      const { ctx, img } = this;
      const open = this.shown * JAW.maxOpen;
      const { x, y, w, h } = CROP;
      ctx.clearRect(0, 0, w, h);

      if (open < 0.4) {                       // fast path: plain photo
        ctx.drawImage(img, x, y, w, h, 0, 0, w, h);
        return;
      }

      const rel = v => v - y;                 // photo-space -> canvas-space
      const top = rel(JAW.start), end = rel(JAW.end);
      ctx.drawImage(img, x, y, w, top, 0, 0, w, top);           // above the mouth
      ctx.drawImage(img, x, y + end, w, h - end, 0, end, w, h - end); // below the neck

      const disp = py => {                    // jaw displacement profile (smoothstep)
        const s = t => t * t * (3 - 2 * t);
        if (py <= JAW.start || py >= JAW.end) return 0;
        if (py < JAW.full) return open * s((py - JAW.start) / (JAW.full - JAW.start));
        if (py <= JAW.hold) return open;
        return open * (1 - s((py - JAW.hold) / (JAW.end - JAW.hold)));
      };
      for (let py = JAW.start; py < JAW.end; py++) {
        const d0 = disp(py), d1 = disp(py + 1);
        const dh = Math.max(1, Math.ceil(d1 - d0 + 1)) + 0.5;
        ctx.drawImage(img, x, py, w, 1, 0, rel(py) + d0, w, dh);
      }

      // mouth interior revealed between the teeth and the lowered lip
      const my = rel(MOUTH.teethY);
      const g = ctx.createLinearGradient(0, my, 0, my + open);
      g.addColorStop(0, '#2a0d10');
      g.addColorStop(1, '#5a1c22');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.ellipse(MOUTH.cx - x, my + open * 0.45, MOUTH.rx * (0.8 + 0.2 * this.shown), open * 0.5, 0, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  document.querySelectorAll('.avatar').forEach(el => {
    const avatar = new PortfolioAvatar(el);
    window.omarAvatar = avatar;
    if (new URLSearchParams(location.search).get('demo') === 'talk') {
      const loop = () => { avatar.speakFor(2600); setTimeout(loop, 3600); };
      setTimeout(loop, 600);
    }
  });
})();
