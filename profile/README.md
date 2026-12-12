# profile/ - single source of truth

The Experience PDF (and, from v0.5, the RAG index) are generated from these files only.

| Path | What | Edited by |
|---|---|---|
| `cv.yml` | identity, summary, skills, experience, education, certificates (from the CV) | you |
| `repos.yml` | which public repos are included, and as a full page (`feature`) or one line (`appendix`) | you |
| `projects/*.md` | one write-up per feature project: **What is built (verified)** / **Not built yet** | reviewed by you |
| `facts/*.json` | counted from the code by `ingest/collect_facts.py` (languages, libraries, tests, Docker) | generated |

Rules: private repositories are never cloned or ingested. A private project may appear as a `concept` page (idea and architecture only, no repo link, no client names or figures); a project page only claims what the code
contains and puts everything else under "Not built yet".

## Rebuild

```bash
pip install -r ingest/requirements.txt && playwright install chromium
python ingest/collect_facts.py --repos-dir <folder with one clone per repo>
python ingest/build_pdf.py          # -> assets/omar-experience.pdf
```
