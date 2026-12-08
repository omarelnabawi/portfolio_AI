# Omar El Nabawi — Portfolio

Personal portfolio: AI Engineer focused on RAG systems, AI agents and applied ML.

Static site (HTML / CSS / vanilla JS) — no build step.

## Files

```
index.html   # content
style.css    # design tokens (dark + light themes) and layout
script.js    # theme toggle, nav, reveal animations, contact form (mailto)
avatar.js    # animated portrait (canvas): idle / listening / thinking / talking
assets/      # omar.webp (transparent cut-out)
```

## Run locally

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000.

## Roadmap

- v0.1 content synced with the CV
- v0.2 visual redesign (this version)
- v0.3 animated hero avatar (done: WebGL mesh-warp of the photo in `avatar.js` — blink, brows, smile, jaw, breathing; API `setState` / `setLevel`)
- v0.4 experience PDF generated from GitHub
- v0.5 RAG backend, v0.6 chat UI
- v1.0 talking avatar + voice: tiny-voca TTS (+ voice conversion to the owner's own voice)
- later: 3D avatar (hands / body gestures) — a single photo cannot animate hands
