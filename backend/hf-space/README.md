---
title: Omar portfolio assistant
emoji: 💬
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# Deploying the backend to a Hugging Face Space

1. Create a new Space, SDK **Docker**. Replace its README.md with this file (the block above is the Space config).
2. Push these paths into the Space repo, keeping the layout: `backend/` (without `index/` and `.env`), `profile/`, and a
   root `Dockerfile` that is a copy of `backend/Dockerfile` (paths in it are relative to the repo root).
3. Space → Settings → **Variables and secrets**: add secrets `GROQ_API_KEY` and `GOOGLE_API_KEY`; add variable
   `ALLOWED_ORIGINS=https://omarelnabawi.github.io`.
4. When the Space is running, put its URL in `config.js` (`chatApi`) in the portfolio repo and publish the site.
5. Check `https://<space>.hf.space/health` returns `{"status":"ok", ... "llm_configured": true}`.
