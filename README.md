# Omar El Nabawi · AI Engineer portfolio

Live site: <https://omarelnabawi.github.io/portfolio_AI/>

A bilingual (English / Arabic, RTL) portfolio with light and dark themes, recruiter quick answers, downloadable CVs and a
floating AI assistant that answers from my own documents. Static front end (HTML / CSS / vanilla JS) plus a small
FastAPI backend for the assistant.

## What is where

| Path | What |
|---|---|
| `index.template.html` | The page. Each `[[English \|\| عربي]]` is one bilingual string. |
| `index.html` | **Generated** from the template: `python tools/build_index.py`. CI fails if it is out of date. |
| `style.css`, `script.js` | Theme (warm paper / warm charcoal, one accent), language toggle, menu, contact form (`mailto:`). |
| `chat.js`, `config.js` | Floating assistant. Streams from the backend when `chatApi` is set in `config.js`; otherwise answers from the page's own quick answers. |
| `expressions.js`, `assets/avatar/manifest.json` | Expression photos driven by the chat (blink, thinking, talking, smile...). Only `neutral` is required. |
| `assets/` | Portrait, `omar-cv.pdf` (2-page CV), `omar-experience.pdf` (project write-ups verified from GitHub). |
| `backend/` | RAG API (FastAPI): hybrid retrieval (BM25 + dense vectors, reciprocal-rank fusion), Groq → Gemini fallback, SSE streaming, rate limits, evaluation set, tests. See [`backend/README.md`](backend/README.md). |
| `profile/`, `ingest/` | Single source of truth for the CV, the PDFs and the RAG index. See [`profile/README.md`](profile/README.md). |
| `api/`, `vercel.json`, `requirements.txt` | Vercel entry point for the backend. |

## Run the site locally

```bash
python tools/build_index.py      # only after editing index.template.html
python3 -m http.server 8000      # open http://localhost:8000
```

## Run the assistant backend locally

```bash
cd backend
pip install -e . pytest pytest-asyncio
cp .env.example .env             # add GROQ_API_KEY and GOOGLE_API_KEY (never commit them)
python -m scripts.build_index
uvicorn app.main:app --port 8000
python -m pytest                 # offline: mocked LLM, no keys needed
```

Then set `chatApi` in `config.js` to `http://localhost:8000` to try the chat against it.

## Deploying

- **Site:** GitHub Pages from the `main` branch (root).
- **Backend:** Vercel (free Hobby plan) using `api/index.py`, with embeddings from the Gemini API (`EMBEDDER=gemini`).
  Environment variables: `GROQ_API_KEY`, `GOOGLE_API_KEY`, `EMBEDDER=gemini`, `ALLOWED_ORIGINS=https://omarelnabawi.github.io`.
  Details and limits are in [`backend/README.md`](backend/README.md). After deploying, put the URL in `config.js`.

## How the content is kept honest

Project pages state what the code contains today and what is still in progress. Private repositories are never ingested;
a private project (EXPERTECH) appears only as a sanitized description with no repository link or client data.
The assistant is instructed to answer only from these documents and to say so when it does not know.

## Status

| Part | State |
|---|---|
| Site (design, AR/EN, quick answers, CVs) | Done |
| RAG backend | Live on Vercel: Groq → Gemini, Gemini embeddings, curated bilingual FAQ chunks, persona/safety probe (`backend/eval/live_probe.py`) |
| Live chat | Connected (`config.js` → Vercel); falls back to quick answers if the API is down |
| EXPERTECH | Described as built and tested (assistant with tools, document RAG, reports), private, not yet deployed |
| Mini RAG | Hidden from the site, CV and assistant until retrieval is built (`tier: hidden` in `profile/repos.yml`) |
| Expression photos | Waiting for photos (see `assets/avatar/manifest.json`) |
| Voice (tiny-voca + voice conversion) | Not started; needs recordings |

## Version history

v0.1 content from the CV · v0.2 redesign · v0.3 animated portrait experiment · v0.4 experience PDF from GitHub ·
v0.5 RAG backend · v0.6 calm redesign, AR/EN, recruiter quick answers, chat widget, expression system, 2-page CV · v0.7 live backend, curated FAQ, CV with QR to the online copy.

## Contact form and "send this chat to Omar"
`POST /contact` and `POST /share-chat` email the owner through Resend (plain text, `Reply-To` = the visitor). Chats are never stored; a conversation is sent only when the visitor clicks the button and ticks the consent box. Protection: honeypot field, 3 messages / 10 min / IP, 30 / day. Set `RESEND_API_KEY` (and optionally `NOTIFY_TO`) in Vercel; without it the form falls back to `mailto:`.

## Analytics (optional)
Umami Cloud, no cookies, respects Do Not Track. Create a website on umami.is for `omarelnabawi.github.io` and put its Website ID in `config.js` (`umamiId`). Empty = nothing loads. Tracked: page views, visit duration (from Umami), and event names only: `chat-open`, `chat-question`, `chat-shared`, `contact-form-sent`, `cv-download`, `contact-click` (tel/email/linkedin/github). Chat and form text are never sent. Ad blockers hide some visits, so the numbers are a lower bound.
