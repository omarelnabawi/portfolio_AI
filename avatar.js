/**
 * Animated portrait (v0.3.1) — WebGL mesh warp of a single photo.
 *
 * A dense grid mesh is textured with the photo; a vertex shader moves vertices
 * (never the texture) so the image deforms smoothly:
 *   jaw (mouth opening), brows (raise / furrow), smile, chest breathing.
 * The fragment shader adds blinking (eyelid skin sampled from just above the
 * eye) and the dark mouth interior.
 *
 * Behaviour engine: each state sets expression targets, springs smooth them,
 * and idle adds random blinks, brow flicks and glances of life.
 *
 * Public API (used later by chat / voice):
 *   avatar.setState('idle' | 'listening' | 'thinking' | 'talking')
 *   avatar.setLevel(0..1)      // audio amplitude / mouth opening while talking
 *   avatar.speakFor(ms)        // fake speech envelope (no audio) for demos
 *
 * NOTE: a single photo has no hands (they're in the pockets), so this version
 * animates face + head + chest. Hands/gestures need a different asset (v-B: 3D).
 */
(function () {
  // Crop of the source photo (px) and face landmarks, all in photo pixels.
  const CROP = { x: 130, y: 150, w: 830, h: 980 };
  const GRID = { x: 104, y: 122 };

  const STATUS = { idle: 'Online', listening: 'Listening…', thinking: 'Thinking…', talking: 'Speaking…' };

  const VERT = `
    precision highp float;
    attribute vec2 aUV;
    uniform vec4 uCrop;            // x, y, w, h (photo px)
    uniform vec2 uTexSize;         // whole photo size (px)
    varying vec2 vUpUV;
    uniform float uOpen;           // jaw opening, px
    uniform float uBrowL, uBrowR;  // raise (+) / lower (-), -1..1
    uniform float uFurrow;         // 0..1
    uniform float uSmile;          // 0..1
    uniform float uBreath;         // -1..1
    varying vec2 vUV;
    varying vec2 vPos;             // warped position, photo px
    varying vec2 vOrig;            // original position, photo px

    float g(vec2 p, vec2 c, vec2 s) { vec2 d = (p - c) / s; return exp(-dot(d, d)); }

    void main() {
      vec2 P = uCrop.xy + aUV * uCrop.zw;
      vec2 D = vec2(0.0);

      // jaw: rows between lip line and neck, restricted to the face width
      float maskX = exp(-pow((P.x - 540.0) / 120.0, 2.0));
      float up = smoothstep(405.0, 440.0, P.y);
      float down = 1.0 - smoothstep(470.0, 505.0, P.y);
      D.y += uOpen * up * down * maskX;

      // brows (tilted along the face), with feathered falloff
      D.y -= uBrowL * 9.0 * g(P, vec2(508.0, 297.0), vec2(36.0, 13.0));
      D.y -= uBrowR * 9.0 * g(P, vec2(593.0, 318.0), vec2(38.0, 13.0));
      // furrow: inner ends pull together and down
      D += uFurrow * vec2( 6.0, 4.0) * g(P, vec2(535.0, 303.0), vec2(16.0, 12.0));
      D += uFurrow * vec2(-6.0, 4.0) * g(P, vec2(568.0, 313.0), vec2(16.0, 12.0));

      // smile: mouth corners out/up, cheeks lift
      D += uSmile * vec2(-3.5, -6.0) * g(P, vec2(497.0, 388.0), vec2(20.0, 18.0));
      D += uSmile * vec2( 3.5, -6.0) * g(P, vec2(581.0, 402.0), vec2(20.0, 18.0));
      D.y -= uSmile * 3.0 * g(P, vec2(500.0, 350.0), vec2(30.0, 16.0));
      D.y -= uSmile * 3.0 * g(P, vec2(605.0, 362.0), vec2(30.0, 16.0));

      // chest / shoulders breathing (grows with distance below the collar)
      float body = smoothstep(500.0, 760.0, P.y);
      D.y -= uBreath * 6.0 * body;
      D.x += uBreath * 0.0;

      vUV = P / uTexSize;                       // texture coords in whole-photo space
      vUpUV = vec2(sin(0.185), -cos(0.185)) * 11.0 / uTexSize;
      vOrig = P;
      vPos = P + D;
      vec2 n = (vPos - uCrop.xy) / uCrop.zw;
      gl_Position = vec4(n.x * 2.0 - 1.0, 1.0 - n.y * 2.0, 0.0, 1.0);
    }`;

  const FRAG = `
    #ifdef GL_FRAGMENT_PRECISION_HIGH
    precision highp float;
    #else
    precision mediump float;
    #endif
    uniform sampler2D uTex;
    uniform float uOpen, uBlink;
    varying vec2 vUV;
    varying vec2 vUpUV;
    varying vec2 vPos;
    varying vec2 vOrig;

    const float ANG = 0.185;   // face tilt (rad)

    vec2 rot(vec2 p) { float c = cos(ANG), s = sin(ANG); return vec2(c * p.x + s * p.y, -s * p.x + c * p.y); }

    // returns eyelid coverage (0..1) and lash-line weight in zw
    vec2 lid(vec2 p, vec2 c, float blink) {
      vec2 q = rot(p - c);
      float e = length(q / vec2(24.0, 9.5));              // inside eye ellipse < 1
      float inside = 1.0 - smoothstep(0.82, 1.0, e);
      float edge = -9.5 + 19.0 * blink;                   // lid descends from the top
      float cover = inside * (1.0 - smoothstep(edge - 1.5, edge + 1.5, q.y)) ;
      float lash = inside * (1.0 - smoothstep(0.0, 2.2, abs(q.y - edge))) * step(0.05, blink);
      return vec2(cover, lash);
    }

    void main() {
      vec4 col = texture2D(uTex, vUV);

      // blink: replace the eye with lid skin taken from just above it
      if (uBlink > 0.02) {
        vec2 lL = lid(vOrig, vec2(510.0, 319.0), uBlink);
        vec2 lR = lid(vOrig, vec2(590.0, 333.0), uBlink);
        vec4 skin = texture2D(uTex, vUV + vUpUV);        // skin just above the eye
        float cover = max(lL.x, lR.x);
        float lash = max(lL.y, lR.y);
        col = mix(col, skin, cover);
        col.rgb = mix(col.rgb, vec3(0.10, 0.05, 0.04), lash * 0.75);
      }

      // mouth interior revealed between the teeth line and the lowered lip
      if (uOpen > 0.5) {
        vec2 m = vec2(538.0, 403.0 + uOpen * 0.38);
        vec2 d = (vPos - m) / vec2(25.0 + uOpen * 0.7, uOpen * 0.42);
        float inMouth = 1.0 - smoothstep(0.85, 1.0, length(d));
        vec3 dark = mix(vec3(0.16, 0.05, 0.06), vec3(0.35, 0.11, 0.14), smoothstep(-1.0, 1.0, d.y));
        col.rgb = mix(col.rgb, dark, inMouth * col.a);
      }
      gl_FragColor = col;
    }`;

  const lerp = (a, b, t) => a + (b - a) * t;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  class PortfolioAvatar {
    constructor(root) {
      this.root = root;
      this.canvas = root.querySelector('.avatar-canvas');
      this.stage = root.querySelector('.avatar-stage');
      this.statusEl = root.querySelector('.avatar-status-text');
      this.canvas.width = CROP.w;
      this.canvas.height = CROP.h;
      this.state = 'idle';
      this.level = 0;
      // expression values (current) and targets
      this.cur = { open: 0, browL: 0, browR: 0, furrow: 0, smile: 0, breath: 0, blink: 0, yaw: 0, pitch: 0, roll: 0 };
      this.tgt = { browL: 0, browR: 0, furrow: 0, smile: 0, yaw: 0, pitch: 0, roll: 0 };
      this.cursor = { x: 0, y: 0 };
      this.nextBlink = performance.now() + 1500;
      this.blinkT = -1;
      this.nextFlick = performance.now() + 3000;
      this.reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      this.gl = this.initGL();

      this.img = new Image();
      this.img.onload = () => {
        if (this.gl) this.uploadTexture();
        else this.staticFallback();
        this.ready = true;
        root.classList.add('is-ready');
        this.render();
      };
      this.img.src = root.dataset.src;

      window.addEventListener('pointermove', e => {
        const r = root.getBoundingClientRect();
        this.cursor.x = clamp((e.clientX - (r.left + r.width / 2)) / (window.innerWidth * 0.5), -1, 1);
        this.cursor.y = clamp((e.clientY - (r.top + r.height / 3)) / (window.innerHeight * 0.5), -1, 1);
      }, { passive: true });

      this.setState('idle');
      this.last = performance.now();
      if (!this.reduced) requestAnimationFrame(t => this.loop(t));
    }

    /* ---------- WebGL ---------- */
    initGL() {
      const gl = this.canvas.getContext('webgl', { premultipliedAlpha: true, alpha: true, antialias: true });
      if (!gl) return null;
      const sh = (type, src) => {
        const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { console.warn(gl.getShaderInfoLog(s)); return null; }
        return s;
      };
      const vs = sh(gl.VERTEX_SHADER, VERT), fs = sh(gl.FRAGMENT_SHADER, FRAG);
      if (!vs || !fs) return null;
      const prog = gl.createProgram();
      gl.attachShader(prog, vs); gl.attachShader(prog, fs); gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.warn(gl.getProgramInfoLog(prog)); return null; }
      gl.useProgram(prog);
      this.prog = prog;
      this.u = {};
      ['uCrop', 'uTexSize', 'uOpen', 'uBrowL', 'uBrowR', 'uFurrow', 'uSmile', 'uBreath', 'uBlink', 'uTex']
        .forEach(n => (this.u[n] = gl.getUniformLocation(prog, n)));

      // grid mesh
      const verts = [], idx = [];
      for (let j = 0; j <= GRID.y; j++) for (let i = 0; i <= GRID.x; i++) verts.push(i / GRID.x, j / GRID.y);
      for (let j = 0; j < GRID.y; j++) for (let i = 0; i < GRID.x; i++) {
        const a = j * (GRID.x + 1) + i, b = a + 1, c = a + GRID.x + 1, d = c + 1;
        idx.push(a, b, c, b, d, c);
      }
      const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(verts), gl.STATIC_DRAW);
      const loc = gl.getAttribLocation(prog, 'aUV');
      gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
      const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx), gl.STATIC_DRAW);
      this.indexCount = idx.length;
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.viewport(0, 0, CROP.w, CROP.h);
      return gl;
    }

    uploadTexture() {
      const gl = this.gl;
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.img);
      // texture covers the whole photo; remap uv (crop) -> uv (photo) in JS via texture matrix
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.uniform1i(this.u.uTex, 0);
      gl.uniform2f(this.u.uTexSize, this.img.naturalWidth, this.img.naturalHeight);
    }

    staticFallback() {
      // no WebGL: show the plain photo (canvas context is locked once WebGL failed)
      const im = this.img.cloneNode();
      im.className = 'avatar-canvas';
      im.style.objectFit = 'none';
      im.style.objectPosition = `-${CROP.x}px -${CROP.y}px`;
      im.style.width = CROP.w + 'px'; im.style.height = CROP.h + 'px';
      this.canvas.replaceWith(im);
      this.reduced = true;
    }

    /* ---------- states ---------- */
    setState(s) {
      this.state = s;
      this.root.dataset.state = s;
      if (this.statusEl) this.statusEl.textContent = STATUS[s] || '';
      if (s !== 'talking') this.level = 0;
      const t = this.tgt;
      if (s === 'listening') Object.assign(t, { browL: 0.55, browR: 0.55, furrow: 0, smile: 0.25, roll: -0.03 });
      else if (s === 'thinking') Object.assign(t, { browL: 0.6, browR: -0.2, furrow: 0.55, smile: -0.15, roll: 0.05 });
      else if (s === 'talking') Object.assign(t, { browL: 0.1, browR: 0.1, furrow: 0, smile: 0.2, roll: 0 });
      else Object.assign(t, { browL: 0, browR: 0, furrow: 0, smile: 0, roll: 0 });
    }

    setLevel(v) { this.level = clamp(v, 0, 1); }

    speakFor(ms) {
      this.setState('talking');
      const t0 = performance.now();
      const tick = now => {
        const t = now - t0;
        if (t > ms) { this.setState('idle'); return; }
        this.setLevel(Math.abs(Math.sin(t / 95)) * (0.55 + 0.45 * Math.abs(Math.sin(t / 430))));
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    }

    /* ---------- behaviour + render ---------- */
    loop(now) {
      const dt = Math.min(0.05, (now - this.last) / 1000);
      this.last = now;
      const c = this.cur, t = this.tgt;

      // blinks (more often while talking / listening)
      if (this.blinkT < 0 && now > this.nextBlink) this.blinkT = 0;
      if (this.blinkT >= 0) {
        this.blinkT += dt / 0.17;                           // ~170ms blink
        c.blink = Math.sin(clamp(this.blinkT, 0, 1) * Math.PI);
        if (this.blinkT >= 1) {
          this.blinkT = -1; c.blink = 0;
          const base = this.state === 'idle' ? 3200 : 2400;
          this.nextBlink = now + base + Math.random() * 2600;
          if (Math.random() < 0.18) this.nextBlink = now + 220;   // double blink
        }
      }

      // idle "life": occasional brow flick, small smile shifts
      let extraBrow = 0, extraSmile = 0;
      if (now > this.nextFlick) { this.flick = now; this.nextFlick = now + 3500 + Math.random() * 4500; this.flickAmt = 0.3 + Math.random() * 0.3; }
      if (this.flick && now - this.flick < 700) extraBrow = Math.sin(((now - this.flick) / 700) * Math.PI) * this.flickAmt;
      extraSmile = Math.sin(now / 2600) * 0.08;

      // talking: emphasise peaks with the brows, nod with the level
      const talk = this.state === 'talking' ? this.level : 0;
      const emph = this.state === 'talking' ? Math.max(0, talk - 0.55) * 1.2 : 0;

      const k = 1 - Math.pow(0.002, dt);
      c.open = lerp(c.open, this.level * 12, Math.min(1, k * 1.8));
      c.browL = lerp(c.browL, t.browL + extraBrow + emph, k);
      c.browR = lerp(c.browR, t.browR + extraBrow * 0.8 + emph, k);
      c.furrow = lerp(c.furrow, t.furrow, k);
      c.smile = lerp(c.smile, t.smile + extraSmile, k);
      c.breath = Math.sin(now / 1500);
      c.yaw = lerp(c.yaw, this.cursor.x, k * 0.5);
      c.pitch = lerp(c.pitch, this.cursor.y, k * 0.5);
      c.roll = lerp(c.roll, t.roll, k * 0.5);

      this.stage.style.transform =
        `perspective(900px) rotateY(${c.yaw * 7}deg) rotateX(${-c.pitch * 4}deg) rotateZ(${c.roll * 57 + Math.sin(now / 2300) * 0.5}deg) ` +
        `translateY(${(c.open / 12) * 3}px) scale(${1 + (c.breath * 0.5 + 0.5) * 0.006})`;
      this.root.style.setProperty('--level', clamp(c.open / 12, 0, 1).toFixed(3));

      this.render();
      requestAnimationFrame(tt => this.loop(tt));
    }

    render() {
      const gl = this.gl;
      if (!gl || !this.ready) return;
      const c = this.cur, u = this.u;
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform4f(u.uCrop, CROP.x, CROP.y, CROP.w, CROP.h);
      gl.uniform1f(u.uOpen, c.open);
      gl.uniform1f(u.uBrowL, c.browL); gl.uniform1f(u.uBrowR, c.browR);
      gl.uniform1f(u.uFurrow, c.furrow); gl.uniform1f(u.uSmile, c.smile);
      gl.uniform1f(u.uBreath, c.breath); gl.uniform1f(u.uBlink, c.blink);
      gl.drawElements(gl.TRIANGLES, this.indexCount, gl.UNSIGNED_SHORT, 0);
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
